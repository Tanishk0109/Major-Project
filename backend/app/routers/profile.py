import os
import threading
import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, Response, UploadFile, status

from app.auth.dependencies import get_current_user, require_recruiter
from app.cache import cache
from app.database.repositories import ResumeProfileRepository, UserRepository
from app.profile_service import build_resume_profile
from app.bulk_resume_processor import process_bulk_resumes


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
    current_user: Dict[str, Any] = Depends(require_recruiter),
):
    """Upload a résumé, verify linked certificates, and save the user profile."""

    target_id = target_user_id or current_user["id"]
    if target_id != current_user["id"]:
        if current_user.get("role") != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Recruiters can only build and view their own résumé profile.",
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

        file_bytes = b"".join(chunks)

        client_ip = request.client.host if request.client else "unknown"
        profile = await build_resume_profile(
            user_id=target_id,
            file_bytes=file_bytes,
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
    current_user: Dict[str, Any] = Depends(require_recruiter),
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
    current_user: Dict[str, Any] = Depends(require_recruiter),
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


# --------------------------------------------------
# Bulk Resume Screening
# --------------------------------------------------

@router.post("/score-resumes-bulk")
async def score_resumes_from_excel(
    excel_file: UploadFile = File(..., description="Excel file with resume links"),
    job_description: str = Form(..., description="Job description text"),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """
    Score multiple resumes from Excel file against job description.
    
    This is the recruiter feature integrated into the Resume Profile page.
    
    **Excel Format:**
    - Column: `name` or `candidate_name` (required)
    - Column: `resume_url` or `url` (required)
    
    **Returns:**
    - Scored resumes sorted by match score (highest first)
    - Detailed analysis for each candidate
    """
    try:
        # Validate file type
        if not excel_file.filename.lower().endswith(('.xlsx', '.xls', '.csv')):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only Excel (.xlsx, .xls) and CSV files are supported"
            )

        # Read Excel file
        excel_bytes = await excel_file.read()

        if len(excel_bytes) > 5 * 1024 * 1024:  # 5MB limit
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Excel file too large. Maximum size is 5MB"
            )

        # Validate job description
        if not job_description.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Job description cannot be empty"
            )

        # Process bulk resumes
        results = await process_bulk_resumes(
            excel_bytes,
            excel_file.filename,
            job_description
        )

        return {
            "success": True,
            "excel_filename": excel_file.filename,
            "results": results,
        }

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process bulk resumes: {str(exc)}"
        )
