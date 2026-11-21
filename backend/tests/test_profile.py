import hashlib

import fitz
import pytest

from app.cache import cache
from app.link_verifier import validate_url


CERT_URL = "https://example.edu/certificate.pdf"


def _make_pdf(lines, link_url=None):
    document = fitz.open()
    page = document.new_page()

    y = 72
    for line in lines:
        page.insert_text((72, y), line, fontsize=11)
        y += 24

    if link_url:
        page.insert_link({
            "kind": fitz.LINK_URI,
            "from": fitz.Rect(72, y, 400, y + 14),
            "uri": link_url,
        })

    data = document.tobytes()
    document.close()
    return data


class FakeResponse:
    def __init__(self, data, status_code=200, headers=None):
        self.data = data
        self.status_code = status_code
        self.headers = headers or {"Content-Type": "application/pdf"}

    def iter_content(self, chunk_size=8192):
        yield self.data

    def close(self):
        pass


@pytest.fixture(autouse=True)
def clear_profile_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def patch_link_environment(monkeypatch):
    cert_bytes = _make_pdf(["Verified Certificate", "Issued by Example University"])

    monkeypatch.setattr("app.link_verifier._host_is_allowed", lambda host: True)
    monkeypatch.setattr("app.link_verifier._validate_resolved_ips", lambda host: None)
    monkeypatch.setattr(
        "app.link_verifier.requests.Session.get",
        lambda session, url, **kwargs: FakeResponse(cert_bytes),
    )
    monkeypatch.setattr(
        "app.profile_service.analyze_skills_locally",
        lambda text: {
            "skills": [{
                "name": "Python",
                "category": "Programming Language",
                "evidence": "Python",
                "evidence_type": "explicit",
            }],
            "projects": [],
            "summary": "Candidate studied computer science.",
        },
    )

    class FakeBlockchainService:
        @staticmethod
        def get_credential_status(sha256_hash):
            return {
                "registered": True,
                "revoked": False,
                "valid": True,
                "issuer": "0x0000000000000000000000000000000000000001",
            }

    monkeypatch.setattr("app.routers.blockchain.service", FakeBlockchainService())
    return cert_bytes


@pytest.mark.asyncio
async def test_profile_extracts_links_verifies_and_stores(client, recruiter_token, patch_link_environment):
    cert_bytes = patch_link_environment
    resume_bytes = _make_pdf(
        [
            "Jane Doe",
            "Bachelor of Technology in Computer Science",
            "Skills: Python, FastAPI, React",
            f"Certificate: {CERT_URL}",
        ],
        link_url=CERT_URL,
    )

    response = await client.post(
        "/api/profile/resume",
        files={"file": ("resume.pdf", resume_bytes, "application/pdf")},
        headers={"Authorization": f"Bearer {recruiter_token}"},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    profile = payload["profile"]

    assert profile["personal_details"]["student_name"] == "Jane Doe"
    assert profile["personal_details"]["degree"] == "Bachelor of Technology"
    assert profile["explicit_skills"]
    assert len(profile["ai_skill_analysis"]["skills"]) == 1
    assert len(profile["certificates"]) == 1

    certificate = profile["certificates"][0]
    assert certificate["status"] == "verified"
    assert certificate["sha256"] == hashlib.sha256(cert_bytes).hexdigest()
    assert certificate["preview_token"]

    preview = await client.get(
        f"/api/profile/preview/{certificate['preview_token']}",
        headers={"Authorization": f"Bearer {recruiter_token}"},
    )
    assert preview.status_code == 200
    assert preview.headers["content-type"] == "image/png"


@pytest.mark.asyncio
async def test_profile_requires_auth(client):
    response = await client.post(
        "/api/profile/resume",
        files={"file": ("resume.pdf", _make_pdf(["Jane Doe"]), "application/pdf")},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_issuer_cannot_access_profile(client, issuer_token, patch_link_environment):
    response = await client.post(
        "/api/profile/resume",
        files={"file": ("resume.pdf", _make_pdf(["Jane Doe"]), "application/pdf")},
        headers={"Authorization": f"Bearer {issuer_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_recruiter_cannot_build_profile_for_another_user(
    client,
    recruiter_token,
    admin_token,
    patch_link_environment,
):
    users = await client.get(
        "/api/auth/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    target = next(u for u in users.json() if u["email"] == "admin@test.org")

    response = await client.post(
        f"/api/profile/resume?target_user_id={target['id']}",
        files={"file": ("resume.pdf", _make_pdf(["Jane Doe"]), "application/pdf")},
        headers={"Authorization": f"Bearer {recruiter_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_build_profile_for_another_user(client, viewer_token, admin_token, patch_link_environment):
    users = await client.get(
        "/api/auth/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    target = next(u for u in users.json() if u["email"] == "admin@test.org")

    response = await client.post(
        f"/api/profile/resume?target_user_id={target['id']}",
        files={"file": ("resume.pdf", _make_pdf(["Jane Doe"]), "application/pdf")},
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_build_profile_for_another_user(client, admin_token, patch_link_environment):
    users = await client.get(
        "/api/auth/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    target = next(u for u in users.json() if u["email"] == "viewer@test.org")

    resume_bytes = _make_pdf(
        ["John Smith", f"Certificate: {CERT_URL}"],
        link_url=CERT_URL,
    )
    response = await client.post(
        f"/api/profile/resume?target_user_id={target['id']}",
        files={"file": ("resume.pdf", resume_bytes, "application/pdf")},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["profile"]["user_id"] == target["id"]

    stored = await client.get(
        f"/api/profile/{target['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert stored.status_code == 200
    assert stored.json()["personal_details"]["student_name"] == "John Smith"


@pytest.mark.asyncio
async def test_unsafe_urls_are_rejected():
    with pytest.raises(ValueError):
        validate_url("file:///etc/passwd")
