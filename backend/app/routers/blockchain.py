import hashlib
import logging
import os
from typing import Any, Dict, Optional

import requests
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from pydantic import BaseModel, Field

from app.auth.dependencies import require_issuer, get_optional_user
from app.blockchain_service import BlockchainService
from app.database.repositories import AuditLogRepository, CredentialRepository
from app.file_inspector import detect_file_type, get_mime_type, is_denied_extension

router = APIRouter(prefix="/api/blockchain", tags=["Blockchain Operations"])

service = BlockchainService()
logger = logging.getLogger("blockintel.blockchain")

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
CHUNK_SIZE = 1024 * 1024  # 1 MB
PINATA_API_URL = "https://api.pinata.cloud/pinning/pinFileToIPFS"
PINATA_GATEWAY = os.getenv("PINATA_GATEWAY_URL", "https://gateway.pinata.cloud")


def pin_file_to_pinata(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Upload a PDF to Pinata and return its IPFS metadata."""
    jwt = os.getenv("PINATA_JWT")
    api_key = os.getenv("PINATA_API_KEY")
    secret_api_key = os.getenv("PINATA_SECRET_API_KEY")

    if not jwt and not (api_key and secret_api_key):
        raise RuntimeError(
            "Pinata credentials are missing. Set PINATA_JWT or PINATA_API_KEY and PINATA_SECRET_API_KEY in backend/.env."
        )

    headers: Dict[str, str] = {}
    if jwt:
        headers["Authorization"] = f"Bearer {jwt}"
    else:
        headers["pinata_api_key"] = api_key
        headers["pinata_secret_api_key"] = secret_api_key

    files = {"file": (filename, file_bytes, get_mime_type(detect_file_type(file_bytes, filename)))}
    response = requests.post(PINATA_API_URL, files=files, headers=headers, timeout=120)

    if response.status_code >= 400:
        detail = response.text
        try:
            detail = response.json().get("error", response.text)
        except ValueError:
            pass
        raise RuntimeError(f"Pinata upload failed: {detail}")

    payload = response.json()
    ipfs_hash = payload.get("IpfsHash") or payload.get("ipfsHash")
    if not ipfs_hash:
        raise RuntimeError(f"Pinata response did not include an IPFS hash: {payload}")

    return {
        "storage": "pinata",
        "ipfs_hash": ipfs_hash,
        "ipfs_url": f"{PINATA_GATEWAY}/ipfs/{ipfs_hash}",
        "original_filename": filename,
        "pinata_response": payload,
    }


class CredentialHashRequest(BaseModel):
    sha256_hash: str = Field(
        ...,
        min_length=64,
        max_length=66,
        description="SHA-256 hash in hexadecimal format, optionally prefixed with 0x",
    )


@router.get("/status")
def blockchain_status():
    """Public: Check Ethereum Sepolia connection, contract address, and issuer status."""
    try:
        return service.connection_status()
    except Exception:
        logger.exception("Blockchain status check failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Blockchain node connection unavailable. Check backend logs.",
        )


@router.get("/history")
def blockchain_history(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    query: Optional[str] = Query(None, description="Filter by hash, tx hash or issuer"),
):
    """
    Public: Rebuild credential history from CredentialRegistry events on Sepolia.

    This is independent of MongoDB. On-chain records contain only hashes,
    issuers, transaction receipts and timestamps - no filenames or IPFS CIDs.
    """
    try:
        return service.get_onchain_history(page=page, limit=limit, query=query)
    except Exception:
        logger.exception("Sepolia history scan failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Could not scan Sepolia events. Check the RPC connection or set "
                "SEPOLIA_LOGS_RPC_URL in backend/.env to a provider that allows eth_getLogs."
            ),
        )


@router.post("/verify")
async def verify_credential(request: CredentialHashRequest):
    """
    Public: Cryptographically verify a SHA-256 hash against the Ethereum Sepolia smart contract.
    Distinguishes registered active, unregistered, and revoked credentials.
    """
    try:
        blockchain_status = service.get_credential_status(request.sha256_hash)
        is_valid = blockchain_status["valid"]
        is_revoked = blockchain_status["revoked"]
        is_registered = blockchain_status["registered"]

        if is_valid:
            message = "Credential is registered and active on Ethereum Sepolia"
        elif is_revoked:
            message = "Credential has been revoked on Ethereum Sepolia"
        else:
            message = "Credential is not registered on the blockchain"

        # Check for persistent metadata in MongoDB (optional enrichment)
        db_record = await CredentialRepository.get_by_hash(request.sha256_hash)

        return {
            "sha256_hash": request.sha256_hash,
            "registered": is_registered,
            "revoked": is_revoked,
            "valid": is_valid,
            "issuer": blockchain_status.get("issuer"),
            "message": message,
            "metadata_available": db_record is not None,
            "metadata": db_record,
        }

    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    except Exception:
        logger.exception("Credential verification failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Verification failed. Blockchain RPC node is unreachable.",
        )


@router.post("/register")
async def register_credential(
    body: CredentialHashRequest,
    current_user: Dict[str, Any] = Depends(require_issuer),
):
    """
    Issuer Only: Register a raw SHA-256 credential hash on Ethereum Sepolia.
    Requires authenticated issuer or administrator role.
    """
    try:
        tx_hash = service.register_credential(body.sha256_hash)

        # Persist to MongoDB
        try:
            status_info = service.connection_status()
            await CredentialRepository.create_credential(
                credential_hash=body.sha256_hash,
                filename="manual_hash_registration",
                issuer_user_id=current_user["id"],
                issuer_name=current_user["name"],
                network=status_info.get("network", "Sepolia"),
                chain_id=status_info.get("chain_id", 11155111),
                contract_address=status_info.get("contract_address", ""),
                registration_tx_hash=tx_hash,
            )
        except Exception as db_exc:
            logger.warning("MongoDB record creation failed after blockchain success: %s", db_exc)

        await AuditLogRepository.log_event(
            action="credential_registered",
            actor_user_id=current_user["id"],
            actor_email=current_user["email"],
            resource_id=body.sha256_hash,
            success=True,
            details=f"Registered hash on Sepolia. Tx: {tx_hash}",
        )

        return {
            "sha256_hash": body.sha256_hash,
            "transaction_hash": tx_hash,
            "message": "Credential registered successfully on Ethereum Sepolia",
        }

    except ValueError as exc:
        err_msg = str(exc)
        if "already registered" in err_msg.lower():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err_msg)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)

    except Exception as exc:
        message = str(exc)
        if "Not authorized issuer" in message:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The backend signing wallet is not authorized as an issuer on the smart contract.",
            )

        logger.exception("Credential registration failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {message}",
        )


@router.post("/register-upload")
async def register_credential_upload(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(require_issuer),
):
    """
    Issuer Only: Upload a credential file, calculate authoritative SHA-256 fingerprint,
    and register on Ethereum Sepolia with MongoDB persistence.
    Supports PDF, DOCX, images, and other document formats.
    """
    try:
        filename = file.filename or ""

        if is_denied_extension(filename):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Executable files are not allowed. Upload a document, image, or text file.",
            )

        chunks = []
        total_size = 0

        while True:
            chunk = await file.read(CHUNK_SIZE)
            if not chunk:
                break
            total_size += len(chunk)
            if total_size > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="File too large. Maximum allowed size is 10 MB.",
                )
            chunks.append(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The uploaded file is empty.",
            )

        file_bytes = b"".join(chunks)

        safe_filename = filename.replace("\\", "/").split("/")[-1]

        try:
            pinata_result = pin_file_to_pinata(file_bytes, safe_filename)
        except RuntimeError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

        # Compute SHA-256 from raw file bytes
        sha256_hash = hashlib.sha256(file_bytes).hexdigest()

        # Register on Sepolia smart contract
        tx_hash = service.register_credential(sha256_hash)

        # Persist to MongoDB
        status_info = service.connection_status()
        db_persisted = True
        try:
            await CredentialRepository.create_credential(
                credential_hash=sha256_hash,
                filename=safe_filename,
                issuer_user_id=current_user["id"],
                issuer_name=current_user["name"],
                network=status_info.get("network", "Sepolia"),
                chain_id=status_info.get("chain_id", 11155111),
                contract_address=status_info.get("contract_address", ""),
                registration_tx_hash=tx_hash,
                metadata={
                    "file_size_bytes": total_size,
                    "storage": "pinata",
                    "ipfs": pinata_result,
                    "file_type": detect_file_type(file_bytes, safe_filename),
                },
            )
        except Exception as db_exc:
            db_persisted = False
            logger.warning("MongoDB record creation failed after blockchain success: %s", db_exc)

        # Audit log
        await AuditLogRepository.log_event(
            action="credential_registered",
            actor_user_id=current_user["id"],
            actor_email=current_user["email"],
            resource_id=sha256_hash,
            success=True,
            details=f"Registered '{safe_filename}' on Sepolia and pinned to Pinata. Tx: {tx_hash}",
        )

        return {
            "status": "success",
            "filename": safe_filename,
            "sha256_hash": sha256_hash,
            "transaction_hash": tx_hash,
            "message": "Credential registered successfully on Ethereum Sepolia and stored in Pinata",
            "db_persisted": db_persisted,
            "ipfs": pinata_result,
        }

    except HTTPException:
        raise

    except ValueError as exc:
        err_msg = str(exc)
        if "already registered" in err_msg.lower():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err_msg)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)

    except Exception as exc:
        message = str(exc)

        if "Not authorized issuer" in message:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The backend signing wallet is not authorized as an issuer on the smart contract.",
            )

        if "Already registered" in message:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This PDF's hash is already registered on the blockchain.",
            )

        logger.exception("PDF credential registration failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {message}",
        )

    finally:
        await file.close()


@router.post("/revoke")
async def revoke_credential(
    body: CredentialHashRequest,
    current_user: Dict[str, Any] = Depends(require_issuer),
):
    """
    Issuer Only: Revoke a previously registered credential on Ethereum Sepolia.
    Updates the smart contract state and marks the credential revoked in MongoDB.
    """
    clean_hash = body.sha256_hash.strip().lower()
    if clean_hash.startswith("0x"):
        clean_hash = clean_hash[2:]

    try:
        tx_hash = service.revoke_credential(clean_hash)

        # Update MongoDB metadata
        db_updated = True
        try:
            await CredentialRepository.update_revocation(
                credential_hash=clean_hash,
                revocation_tx_hash=tx_hash,
                revoked_by_user_id=current_user["id"],
            )
        except Exception as db_exc:
            db_updated = False
            logger.warning("MongoDB update failed after revocation success: %s", db_exc)

        # Audit log
        await AuditLogRepository.log_event(
            action="credential_revoked",
            actor_user_id=current_user["id"],
            actor_email=current_user["email"],
            resource_id=clean_hash,
            success=True,
            details=f"Revoked credential on Sepolia. Tx: {tx_hash}",
        )

        return {
            "status": "success",
            "sha256_hash": clean_hash,
            "transaction_hash": tx_hash,
            "message": "Credential revoked successfully on Ethereum Sepolia",
            "db_updated": db_updated,
        }

    except ValueError as exc:
        err_msg = str(exc)
        if "already revoked" in err_msg.lower():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err_msg)
        if "not registered" in err_msg.lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=err_msg)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)

    except RuntimeError as exc:
        err_msg = str(exc)
        if "not permitted" in err_msg.lower() or "not authorized" in err_msg.lower():
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=err_msg)
        logger.exception("Revocation runtime error")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=err_msg)

    except Exception as exc:
        logger.exception("Unexpected error revoking credential")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Revocation failed: {str(exc)}",
        )
