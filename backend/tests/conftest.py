import asyncio
import os
import pytest
from httpx import AsyncClient, ASGITransport
from dotenv import load_dotenv

# Ensure backend directory is in path
from pathlib import Path
import sys
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))
load_dotenv(backend_dir / ".env")

# Set test database name to prevent altering main data
os.environ["MONGODB_DATABASE"] = "blockintel_test"

from app.main import app
from app.database.connection import init_db, close_db, get_db
from app.auth.security import hash_password
from app.database.repositories import UserRepository





@pytest.fixture(autouse=True)
async def setup_test_database():
    """Initialize and tear down test database."""
    await init_db()
    db = get_db()

    # Clear test users and credentials before tests
    await db.users.delete_many({})
    await db.credentials.delete_many({})
    await db.audit_logs.delete_many({})
    await db.resume_profiles.delete_many({})

    # Seed test users: admin, issuer, viewer, recruiter, and deactivated_user
    pwd_hash = hash_password("Password123!")

    await UserRepository.create_user(
        name="Test Admin",
        email="admin@test.org",
        password_hash=pwd_hash,
        role="admin",
        is_active=True,
    )

    await UserRepository.create_user(
        name="Test Issuer",
        email="issuer@test.org",
        password_hash=pwd_hash,
        role="issuer",
        is_active=True,
    )

    await UserRepository.create_user(
        name="Test Viewer",
        email="viewer@test.org",
        password_hash=pwd_hash,
        role="viewer",
        is_active=True,
    )

    await UserRepository.create_user(
        name="Test Recruiter",
        email="recruiter@test.org",
        password_hash=pwd_hash,
        role="recruiter",
        is_active=True,
    )

    await UserRepository.create_user(
        name="Deactivated Issuer",
        email="inactive@test.org",
        password_hash=pwd_hash,
        role="issuer",
        is_active=False,
    )

    yield

    # Clean up after all tests
    await db.users.delete_many({})
    await db.credentials.delete_many({})
    await db.audit_logs.delete_many({})
    await db.resume_profiles.delete_many({})
    await close_db()


@pytest.fixture
async def client():
    """Async HTTP test client for FastAPI."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def admin_token(client: AsyncClient):
    resp = await client.post("/api/auth/login", json={"email": "admin@test.org", "password": "Password123!"})
    return resp.json()["access_token"]


@pytest.fixture
async def issuer_token(client: AsyncClient):
    resp = await client.post("/api/auth/login", json={"email": "issuer@test.org", "password": "Password123!"})
    return resp.json()["access_token"]


@pytest.fixture
async def viewer_token(client: AsyncClient):
    resp = await client.post("/api/auth/login", json={"email": "viewer@test.org", "password": "Password123!"})
    return resp.json()["access_token"]


@pytest.fixture
async def recruiter_token(client: AsyncClient):
    resp = await client.post("/api/auth/login", json={"email": "recruiter@test.org", "password": "Password123!"})
    return resp.json()["access_token"]
