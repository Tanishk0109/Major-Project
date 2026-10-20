from unittest.mock import patch
import pytest
from httpx import AsyncClient


DUMMY_HASH = "72ef5c227781aa893649e98723f40e2dcedc3812c3607f1a5b360110d6293576"
NEW_HASH = "1111111122222222333333334444444455555555666666667777777788888888"


@pytest.mark.asyncio
async def test_public_blockchain_status(client: AsyncClient):
    resp = await client.get("/api/blockchain/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "connected" in data
    assert "network" in data


@pytest.mark.asyncio
async def test_public_verify_hash(client: AsyncClient):
    with patch("app.routers.blockchain.service.get_credential_status") as mock_status:
        mock_status.return_value = {
            "sha256_hash": DUMMY_HASH,
            "registered": True,
            "revoked": False,
            "valid": True,
            "issuer": "0xd39a4882d030A8E48D6aAFb5Bb24B05289572407",
        }
        resp = await client.post(
            "/api/blockchain/verify",
            json={"sha256_hash": DUMMY_HASH},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["registered"] is True
        assert data["revoked"] is False
        assert data["valid"] is True
        assert "message" in data


@pytest.mark.asyncio
async def test_register_requires_auth(client: AsyncClient):
    resp = await client.post(
        "/api/blockchain/register",
        json={"sha256_hash": NEW_HASH},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_register_viewer_forbidden(client: AsyncClient, viewer_token: str):
    resp = await client.post(
        "/api/blockchain/register",
        headers={"Authorization": f"Bearer {viewer_token}"},
        json={"sha256_hash": NEW_HASH},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_register_upload_requires_auth(client: AsyncClient):
    resp = await client.post("/api/blockchain/register-upload")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_register_upload_viewer_forbidden(client: AsyncClient, viewer_token: str):
    files = {"file": ("test.pdf", b"%PDF-1.4 dummy pdf bytes", "application/pdf")}
    resp = await client.post(
        "/api/blockchain/register-upload",
        headers={"Authorization": f"Bearer {viewer_token}"},
        files=files,
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_register_upload_pins_to_pinata(client: AsyncClient, issuer_token: str):
    with patch("app.routers.blockchain.pin_file_to_pinata") as mock_pin:
        mock_pin.return_value = {
            "ipfs_hash": "QmPinataTestHash",
            "ipfs_url": "https://gateway.pinata.cloud/ipfs/QmPinataTestHash",
            "storage": "pinata",
        }

        with patch("app.routers.blockchain.service.register_credential") as mock_reg:
            mock_reg.return_value = "0xmockedtxhash1234567890abcdef1234567890abcdef1234567890abcdef12345678"

            files = {"file": ("test.pdf", b"%PDF-1.4 dummy pdf bytes", "application/pdf")}
            resp = await client.post(
                "/api/blockchain/register-upload",
                headers={"Authorization": f"Bearer {issuer_token}"},
                files=files,
            )

            assert resp.status_code == 200
            assert resp.json()["ipfs"]["ipfs_hash"] == "QmPinataTestHash"
            assert resp.json()["ipfs"]["storage"] == "pinata"
            mock_pin.assert_called_once()


@pytest.mark.asyncio
async def test_revoke_requires_auth(client: AsyncClient):
    resp = await client.post(
        "/api/blockchain/revoke",
        json={"sha256_hash": DUMMY_HASH},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_revoke_viewer_forbidden(client: AsyncClient, viewer_token: str):
    resp = await client.post(
        "/api/blockchain/revoke",
        headers={"Authorization": f"Bearer {viewer_token}"},
        json={"sha256_hash": DUMMY_HASH},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_issuer_register_mocked(client: AsyncClient, issuer_token: str):
    with patch("app.routers.blockchain.service.register_credential") as mock_reg:
        mock_reg.return_value = "0xmockedtxhash1234567890abcdef1234567890abcdef1234567890abcdef12345678"

        resp = await client.post(
            "/api/blockchain/register",
            headers={"Authorization": f"Bearer {issuer_token}"},
            json={"sha256_hash": NEW_HASH},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["transaction_hash"].startswith("0xmockedtxhash")
        assert "registered successfully" in data["message"].lower()


@pytest.mark.asyncio
async def test_duplicate_registration_returns_409(client: AsyncClient, issuer_token: str):
    with patch("app.routers.blockchain.service.register_credential") as mock_reg:
        mock_reg.side_effect = ValueError("This credential hash is already registered.")

        resp = await client.post(
            "/api/blockchain/register",
            headers={"Authorization": f"Bearer {issuer_token}"},
            json={"sha256_hash": DUMMY_HASH},
        )
        assert resp.status_code == 409
        assert "already registered" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_issuer_revoke_mocked(client: AsyncClient, issuer_token: str):
    with patch("app.routers.blockchain.service.revoke_credential") as mock_rev:
        mock_rev.return_value = "0xmockedrevoketxhash1234567890abcdef1234567890abcdef1234567890abcdef"

        resp = await client.post(
            "/api/blockchain/revoke",
            headers={"Authorization": f"Bearer {issuer_token}"},
            json={"sha256_hash": NEW_HASH},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["transaction_hash"].startswith("0xmockedrevoke")
        assert "revoked successfully" in data["message"].lower()


@pytest.mark.asyncio
async def test_revoke_already_revoked_returns_409(client: AsyncClient, issuer_token: str):
    with patch("app.routers.blockchain.service.revoke_credential") as mock_rev:
        mock_rev.side_effect = ValueError("This credential hash is already revoked on the blockchain.")

        resp = await client.post(
            "/api/blockchain/revoke",
            headers={"Authorization": f"Bearer {issuer_token}"},
            json={"sha256_hash": NEW_HASH},
        )
        assert resp.status_code == 409
        assert "already revoked" in resp.json()["detail"].lower()
