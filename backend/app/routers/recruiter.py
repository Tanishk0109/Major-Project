"""
Recruiter endpoints for bulk resume screening against job descriptions.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from app.auth.dependencies import get_current_user
from app.bulk_resume_processor import process_bulk_resumes
from app.resume_scorer_custom import score_resume_against_jd

router = APIRouter(prefix="/api/recruiter", tags=["recruiter"])
logger = logging.getLogger("blockintel.recruiter_api")


# --------------------------------------------------
# Single resume scoring
# --------------------------------------------------

@router.post("/score-single")
async def score_single_resume(
    resume: UploadFile = File(..., description="Resume PDF file"),
    job_description: str = Form(..., description="Job description text"),
    current_user: dict = Depends(get_current_user),
):
    """
    Score a single resume against a job description.

    This endpoint allows recruiters to:
    1. Upload a single resume PDF
    2. Provide a job description
    3. Get detailed matching score and analysis

    Returns:
    - overall_score: 0-100 match score
    - skills_score: Skills matching score
    - experience_score: Experience matching score
    - matched_skills: Detailed skill analysis
    - strengths: Top strengths of the candidate
    - gaps: Missing qualifications
    - recommendation: Hire/Interview/Maybe/Reject
    """
    try:
        # Validate file type
        if not resume.filename.lower().endswith(('.pdf', '.docx', '.doc')):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF and DOCX files are supported"
            )

        # Read resume file
        resume_bytes = await resume.read()

        if len(resume_bytes) > 10 * 1024 * 1024:  # 10MB limit
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resume file too large. Maximum size is 10MB"
            )

        # Extract text from resume
        from app.main import inspect_file
        inspection = inspect_file(resume_bytes, resume.filename)
        resume_text = inspection["text_extraction"]["extracted_text"]

        if not resume_text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract text from resume"
            )

        # Score resume against JD
        score = score_resume_against_jd(resume_text, job_description)

        logger.info(
            f"Single resume scored by {current_user.get('email')}: "
            f"score={score['overall_score']}"
        )

        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "filename": resume.filename,
                "score": score,
            }
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception(f"Failed to score single resume: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to score resume: {str(exc)}"
        )


# --------------------------------------------------
# Bulk resume scoring from Excel
# --------------------------------------------------

@router.post("/score-bulk")
async def score_bulk_resumes(
    excel_file: UploadFile = File(..., description="Excel file with resume links"),
    job_description: str = Form(..., description="Job description text"),
    current_user: dict = Depends(get_current_user),
):
    """
    Score multiple resumes from an Excel file against a job description.

    **Excel File Format:**
    The Excel file should contain columns:
    - `name` or `candidate_name` or `candidate`: Candidate name/identifier
    - `resume_url` or `url` or `link`: Direct link to resume PDF

    **Process:**
    1. Parse Excel file to extract resume links
    2. Download resumes from URLs (cached in memory)
    3. Score each resume against the job description
    4. Return sorted results by score

    **Returns:**
    - total_resumes: Total number of resumes found
    - successful_downloads: Successfully downloaded resumes
    - failed_downloads: Failed downloads
    - scores: Array of scored resumes sorted by score (highest first)
    - errors: Array of error details for failed downloads

    **Limits:**
    - Maximum 50 resumes per batch
    - Resume file size limit: 10MB per file
    - Allowed hosts: configured in backend/.env

    **Example Excel:**
    ```
    | name          | resume_url                                    |
    |---------------|-----------------------------------------------|
    | John Doe      | https://example.com/resumes/john.pdf          |
    | Jane Smith    | https://example.com/resumes/jane.pdf          |
    ```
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

        if len(excel_bytes) > 5 * 1024 * 1024:  # 5MB limit for Excel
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
        logger.info(
            f"Bulk resume scoring initiated by {current_user.get('email')}: "
            f"file={excel_file.filename}"
        )

        results = await process_bulk_resumes(
            excel_bytes,
            excel_file.filename,
            job_description
        )

        logger.info(
            f"Bulk scoring completed: {results['successful_downloads']} scored, "
            f"{results['failed_downloads']} failed"
        )

        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "excel_filename": excel_file.filename,
                "results": results,
            }
        )

    except HTTPException:
        raise
    except ValueError as exc:
        # User input validation errors
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )
    except Exception as exc:
        logger.exception(f"Failed to process bulk resumes: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process bulk resumes: {str(exc)}"
        )


# --------------------------------------------------
# Health check
# --------------------------------------------------

@router.get("/health")
async def recruiter_health_check():
    """Check if recruiter service is available."""
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "healthy",
            "scoring_method": "custom_algorithm",
            "features": [
                "single_resume_scoring",
                "bulk_resume_scoring",
                "excel_parsing",
                "keyword_matching",
                "skill_extraction",
                "experience_matching"
            ]
        }
    )
