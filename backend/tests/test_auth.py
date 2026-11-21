import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ["healthy", "degraded"]
    assert "database" in data


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    resp = await client.post(
        "/api/auth/login",
        json={"email": "issuer@test.org", "password": "Password123!"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "issuer@test.org"
    assert data["user"]["role"] == "issuer"
    assert "password_hash" not in data["user"]


@pytest.mark.asyncio
async def test_login_invalid_password(client: AsyncClient):
    resp = await client.post(
        "/api/auth/login",
        json={"email": "issuer@test.org", "password": "WrongPassword!"},
    )
    assert resp.status_code == 401
    assert "Invalid email or password" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_login_unknown_email(client: AsyncClient):
    resp = await client.post(
        "/api/auth/login",
        json={"email": "nonexistent@test.org", "password": "Password123!"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_deactivated_account(client: AsyncClient):
    resp = await client.post(
        "/api/auth/login",
        json={"email": "inactive@test.org", "password": "Password123!"},
    )
    assert resp.status_code == 403
    assert "deactivated" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_me_authenticated(client: AsyncClient, issuer_token: str):
    resp = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {issuer_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "issuer@test.org"
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_get_me_unauthenticated(client: AsyncClient):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_me_invalid_token(client: AsyncClient):
    resp = await client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid.fake.token"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_admin_create_issuer(client: AsyncClient, admin_token: str):
    resp = await client.post(
        "/api/auth/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "New University Issuer",
            "email": "new_issuer@univ.edu",
            "password": "SecurePassword123!",
            "role": "issuer",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "new_issuer@univ.edu"
    assert data["role"] == "issuer"
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_issuer_can_create_recruiter(client: AsyncClient, issuer_token: str):
    resp = await client.post(
        "/api/auth/users",
        headers={"Authorization": f"Bearer {issuer_token}"},
        json={
            "name": "Test Recruiter",
            "email": "new_recruiter@univ.edu",
            "password": "SecurePassword123!",
            "role": "recruiter",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["role"] == "recruiter"


@pytest.mark.asyncio
async def test_admin_list_users(client: AsyncClient, admin_token: str):
    resp = await client.get(
        "/api/auth/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    users = resp.json()
    assert isinstance(users, list)
    assert len(users) >= 3


@pytest.mark.asyncio
async def test_admin_cannot_deactivate_self(client: AsyncClient, admin_token: str):
    me_resp = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    admin_id = me_resp.json()["id"]

    resp = await client.patch(
        f"/api/auth/users/{admin_id}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"is_active": False},
    )
    assert resp.status_code == 400
    assert "cannot deactivate" in resp.json()["detail"].lower()
