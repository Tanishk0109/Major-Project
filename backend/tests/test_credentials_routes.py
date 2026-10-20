from unittest.mock import patch
import pytest
from httpx import AsyncClient
from app.database.repositories import CredentialRepository

TEST_HASH = "aabbccddeeff00112233445566778899aabbccddeeff00112233445566778899"


@pytest.fixture
async def seeded_credential():
    return await CredentialRepository.create_credential(
        credential_hash=TEST_HASH,
        filename="test_transcript.pdf",
        issuer_user_id="user123",
        issuer_name="University Registrar",
        network="Sepolia",
        chain_id=11155111,
        contract_address="0xcf21df85c31abaaedb06678803fdf80361010cef",
        registration_tx_hash="0x1234567890abcdef",
    )


@pytest.mark.asyncio
async def test_history_requires_auth(client: AsyncClient):
    resp = await client.get("/api/credentials/history")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_history_authenticated(client: AsyncClient, issuer_token: str, seeded_credential):
    resp = await client.get(
        "/api/credentials/history",
        headers={"Authorization": f"Bearer {issuer_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1
    assert data["items"][0]["filename"] == "test_transcript.pdf"


@pytest.mark.asyncio
async def test_history_search(client: AsyncClient, issuer_token: str, seeded_credential):
    resp = await client.get(
        "/api/credentials/history?query=transcript",
        headers={"Authorization": f"Bearer {issuer_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1
    assert "transcript" in data["items"][0]["filename"].lower()

    # Query with non-matching string
    resp_empty = await client.get(
        "/api/credentials/history?query=nonexistentfile",
        headers={"Authorization": f"Bearer {issuer_token}"},
    )
    assert resp_empty.status_code == 200
    assert resp_empty.json()["total"] == 0


@pytest.mark.asyncio
async def test_credential_details(client: AsyncClient, issuer_token: str, seeded_credential):
    with patch("app.routers.credentials.blockchain_service.get_credential_status") as mock_bc:
        mock_bc.return_value = {
            "sha256_hash": TEST_HASH,
            "registered": True,
            "revoked": False,
            "valid": True,
            "issuer": "0xd39a4882d030A8E48D6aAFb5Bb24B05289572407",
        }
        resp = await client.get(
            f"/api/credentials/details/{TEST_HASH}",
            headers={"Authorization": f"Bearer {issuer_token}"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["metadata_available"] is True
        assert data["metadata"]["filename"] == "test_transcript.pdf"
        assert "blockchain" in data


@pytest.mark.asyncio
async def test_statistics_endpoint(client: AsyncClient, admin_token: str, seeded_credential):
    resp = await client.get(
        "/api/credentials/statistics",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "database" in data
    assert data["database"]["total_registered"] >= 1
    assert "users" in data
    assert "blockchain" in data
