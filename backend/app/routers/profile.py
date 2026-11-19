import os
import threading
import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile, status

from app.auth.dependencies import get_current_user
from app.cache import cache
from app.database.repositories import ResumeProfileRepository, UserRepository
from app.profile_service import build_resume_profile


router = APIRouter(prefix="/api/profile", tags=["Resume Profile & Linked Certificates"])

MAX_FILE_SIZE = 10 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024
RATE_LIMIT_REQUESTS = int(os.getenv("PROFILE_RATE_LIMIT_REQUESTS", "10"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("PROFILE_RATE_LIMIT_WINDOW", "60"))

_rate_lock = threading.Lock()
_rate_buckets: Dict[str, list[float]] = {}


def _check_rate_limit(user_id: str) -> None:
    now = time.monotonic()
    with _rate_lock:
        hits = [t for t in _rate_buckets.get(user_id, []) if now - t < RATE_LIMIT_WINDOW_SECONDS]
        if len(hits) >= RATE_LIMIT_REQUESTS:
            _rate_buckets[user_id] = hits
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many résumé uploads. Please try again shortly.",
            )
        hits.append(now)
        _rate_buckets[user_id] = hits


@router.post("/resume")
async def upload_resume_for_profile(
    request: Request,
    file: UploadFile = File(...),
    target_user_id: Optional[str] = Query(
        None,
        description="Admin-only: build the profile for another user",
    ),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Upload a résumé, verify linked certificates, and save the user profile."""

    target_id = target_user_id or current_user["id"]
    if target_id != current_user["id"] and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can build a profile for another user.",
        )

    if target_id != current_user["id"]:
        target_user = await UserRepository.get_by_id(target_id)
        if not target_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target user not found.",
            )

    _check_rate_limit(current_user["id"])

    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF résumés are accepted.",
        )

    chunks = []
    total_size = 0
    try:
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

        pdf_bytes = b"".join(chunks)
        if b"%PDF-" not in pdf_bytes[:1024]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The uploaded file does not have a valid PDF signature.",
            )

        client_ip = request.client.host if request.client else "unknown"
        profile = await build_resume_profile(
            user_id=target_id,
            pdf_bytes=pdf_bytes,
            filename=filename.replace("\\", "/").split("/")[-1],
            client_ip=client_ip,
        )

        return {
            "status": "success",
            "message": "Résumé processed and profile stored.",
            "profile": profile,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Résumé processing failed: {exc}",
        )

    finally:
        await file.close()


@router.get("/me")
async def get_my_profile(
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    profile = await ResumeProfileRepository.get_by_user(current_user["id"])
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No résumé profile has been saved for this account yet.",
        )
    return profile


@router.get("/preview/{token}")
async def get_certificate_preview(
    token: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    entry = cache.get(token)
    if not entry or not entry.get("thumbnail"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Preview is no longer available. Re-upload the résumé to regenerate it.",
        )

    is_owner = entry.get("owner_user_id") == current_user["id"]
    if not is_owner and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This certificate preview belongs to another user.",
        )

    return Response(content=entry["thumbnail"], media_type="image/png")


@router.get("/{user_id}")
async def get_user_profile(
    user_id: str,
    _: Dict[str, Any] = Depends(get_current_user),
):
    if _.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator permissions required to view another user's profile.",
        )

    profile = await ResumeProfileRepository.get_by_user(user_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No résumé profile has been saved for this user yet.",
        )
    return profile
