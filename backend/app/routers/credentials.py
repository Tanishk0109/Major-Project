import math
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth.dependencies import get_current_user, get_optional_user
from app.blockchain_service import BlockchainService
from app.database.repositories import CredentialRepository, UserRepository

router = APIRouter(prefix="/api/credentials", tags=["Credential Management & History"])
blockchain_service = BlockchainService()


@router.get("/history")
async def get_credential_history(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    query: Optional[str] = Query(None, description="Search by filename or hash"),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """
    Authenticated: Retrieve paginated history of registered credentials from MongoDB.
    Administrators and viewers see all records; issuers see records registered by them or across the organization.
    """
    # Administrators can view all; issuers see all or can filter
    issuer_filter = None
    if current_user.get("role") == "issuer":
        # Keep issuer scope accessible
        issuer_filter = None

    skip = (page - 1) * limit
    items = await CredentialRepository.list_credentials(
        issuer_user_id=issuer_filter,
        query=query,
        skip=skip,
        limit=limit,
    )
    total = await CredentialRepository.count_credentials(
        issuer_user_id=issuer_filter,
        query=query,
    )

    pages = math.ceil(total / limit) if total > 0 else 1

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": pages,
    }


@router.get("/details/{credential_hash}")
async def get_credential_details(
    credential_hash: str,
    _: Dict[str, Any] = Depends(get_current_user),
):
    """
    Authenticated: Retrieve comprehensive metadata from MongoDB and live status from Ethereum Sepolia.
    """
    clean_hash = credential_hash.strip().lower()
    if clean_hash.startswith("0x"):
        clean_hash = clean_hash[2:]

    # 1. Fetch persistent metadata from MongoDB
    db_record = await CredentialRepository.get_by_hash(clean_hash)

    # 2. Query live smart contract status
    try:
        onchain_status = blockchain_service.get_credential_status(clean_hash)
    except Exception as exc:
        onchain_status = {
            "error": "Blockchain unreachable",
            "registered": None,
            "revoked": None,
            "valid": None,
            "details": str(exc),
        }

    return {
        "credential_hash": clean_hash,
        "metadata_available": db_record is not None,
        "metadata": db_record,
        "blockchain": onchain_status,
    }


@router.get("/statistics")
async def get_dashboard_statistics(
    _: Optional[Dict[str, Any]] = Depends(get_optional_user),
):
    """
    Public or Authenticated: Return genuine counts from MongoDB and blockchain connection.
    Does not fabricate data.
    """
    stats = await CredentialRepository.get_stats()
    user_count = await UserRepository.count_users()
    bc_status = blockchain_service.connection_status()

    return {
        "database": stats,
        "users": {
            "total_users": user_count,
        },
        "blockchain": {
            "connected": bc_status.get("connected", False),
            "network": bc_status.get("network", "Sepolia"),
            "contract_address": bc_status.get("contract_address"),
            "wallet_is_authorized_issuer": bc_status.get("wallet_is_authorized_issuer", False),
        },
    }
