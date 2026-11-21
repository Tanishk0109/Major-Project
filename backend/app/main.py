
import hashlib
import io
import logging

import fitz  # PyMuPDF
import pytesseract
from PIL import Image
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from dotenv import load_dotenv

import os
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware

from app.credential_extractor import extract_credential_fields
from app.link_extractor import (
    deduplicate_links,
    extract_annotation_links,
    extract_urls_from_text,
)
from app.file_inspector import (
    detect_file_type,
    get_mime_type,
    inspect_non_pdf_file,
    is_denied_extension,
)
from app.local_skill_extractor import analyze_skills_locally
from app.routers.blockchain import (
    pin_file_to_pinata,
    router as blockchain_router,
    service as blockchain_service,
)
from app.auth.router import router as auth_router
from app.routers.credentials import router as credentials_router
from app.routers.profile import router as profile_router
from app.routers.recruiter import router as recruiter_router
from app.database.connection import init_db, close_db, check_db_health

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("blockintel")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize MongoDB and ensure indexes
    try:
        await init_db()
    except Exception as exc:
        logger.warning("MongoDB initialization deferred: %s", exc)
    yield
    # Shutdown: Close database connections
    await close_db()


app = FastAPI(
    title="BlockIntel API",
    description="Secure academic credential verification with issuer auth and revocation",
    version="2.0.0",
    lifespan=lifespan,
)

# Configure CORS origins
raw_origins = os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
allowed_origins = [orig.strip() for orig in raw_origins.split(",") if orig.strip()]
if not allowed_origins:
    allowed_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins if "*" not in allowed_origins else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(blockchain_router)
app.include_router(credentials_router)
app.include_router(profile_router)
app.include_router(recruiter_router)


# --------------------------------------------------
# Configuration
# --------------------------------------------------

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_PAGES = 100
MAX_OCR_PAGES = 10
MAX_TEXT_CHARACTERS = 12000
CHUNK_SIZE = 1024 * 1024  # 1 MB
MAX_DETECTED_LINKS = int(os.getenv("RESUME_MAX_LINKS", "20"))


# --------------------------------------------------
# Request models
# --------------------------------------------------

class SkillAnalysisRequest(BaseModel):
    text: str = Field(min_length=1, max_length=12000)


# --------------------------------------------------
# Basic endpoints
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "BlockIntel API is running",
        "objective": "Secure Credential Verification",
        "status": "success",
    }


@app.get("/health")
async def health_check():
    db_ok = await check_db_health()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected",
    }


# --------------------------------------------------
# AI skill analysis
# --------------------------------------------------

@app.post("/api/credentials/analyze-skills")
async def analyze_credential_skills(request: SkillAnalysisRequest):
    """Analyze extracted document text with local NLP, without external AI."""

    try:
        result = await run_in_threadpool(
            analyze_skills_locally,
            request.text,
        )

        return {
            "status": "success",
            "analysis": result,
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except RuntimeError as exc:
        logger.error(
            "Gemini analysis configuration or response error: %s",
            exc,
        )
        raise HTTPException(
            status_code=502,
            detail="AI analysis failed. Check the API configuration and logs.",
        )

    except Exception:
        logger.exception("Gemini skill analysis failed")
        raise HTTPException(
            status_code=502,
            detail="Unable to analyze the document with AI.",
        )


# --------------------------------------------------
# OCR helper
# --------------------------------------------------

def extract_text_with_ocr(document) -> tuple[str, int]:
    """Extract text from scanned PDF pages using Tesseract OCR."""

    page_texts = []
    pages_processed = min(document.page_count, MAX_OCR_PAGES)

    for page_index in range(pages_processed):
        page = document.load_page(page_index)

        # Limit rendering resolution to control memory usage.
        pixmap = page.get_pixmap(dpi=200, alpha=False)
        image_bytes = pixmap.tobytes("png")

        with Image.open(io.BytesIO(image_bytes)) as image:
            text = pytesseract.image_to_string(image, lang="eng")

        page_texts.append(text)

    return "\n\n".join(page_texts).strip(), pages_processed


# --------------------------------------------------
# PDF inspection and SHA-256 calculation
# --------------------------------------------------

def inspect_pdf(pdf_bytes: bytes) -> dict:
    """Validate a PDF, extract metadata and text, and calculate SHA-256."""

    if b"%PDF-" not in pdf_bytes[:1024]:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file does not have a valid PDF signature.",
        )

    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
            if document.is_encrypted:
                raise HTTPException(
                    status_code=400,
                    detail="Password-protected PDFs are not supported.",
                )

            page_count = document.page_count

            if page_count < 1:
                raise HTTPException(
                    status_code=400,
                    detail="The PDF contains no pages.",
                )

            if page_count > MAX_PAGES:
                raise HTTPException(
                    status_code=400,
                    detail=f"The PDF cannot exceed {MAX_PAGES} pages.",
                )

            # Extract available PDF metadata.
            raw_metadata = document.metadata or {}

            metadata_fields = [
                "title",
                "author",
                "subject",
                "keywords",
                "creator",
                "producer",
                "creationDate",
                "modDate",
                "format",
            ]

            metadata = {
                field: raw_metadata.get(field) or None
                for field in metadata_fields
            }

            # Native text extraction is preferred over OCR.
            page_texts = [
                page.get_text("text")
                for page in document
            ]
            extracted_text = "\n\n".join(page_texts).strip()

            # Heuristic only: low text volume may indicate scanned pages.
            ocr_recommended = len(extracted_text) < max(
                30,
                page_count * 30,
            )

            ocr_used = False
            ocr_pages_processed = 0

            if ocr_recommended:
                try:
                    extracted_text, ocr_pages_processed = (
                        extract_text_with_ocr(document)
                    )
                    ocr_used = True

                except HTTPException:
                    raise

                except Exception:
                    # Keep the upload usable if OCR fails.
                    logger.exception("OCR processing failed")
                    extracted_text = "\n\n".join(page_texts).strip()

            # Hash the original PDF bytes, not the extracted text.
            sha256_hash = hashlib.sha256(pdf_bytes).hexdigest()

            credential_fields = extract_credential_fields(
                extracted_text
            )

            detected_links = deduplicate_links(
                extract_urls_from_text(extracted_text)
                + extract_annotation_links(document)
            )[:MAX_DETECTED_LINKS]

    except HTTPException:
        raise

    except Exception:
        logger.exception("PDF inspection failed")
        raise HTTPException(
            status_code=400,
            detail="The PDF is malformed or cannot be read.",
        )

    return {
        "valid": True,
        "file_type": "PDF",
        "page_count": page_count,
        "file_size_bytes": len(pdf_bytes),
        "sha256": sha256_hash,
        "metadata": metadata,
        "credential_fields": credential_fields,
        "detected_links": detected_links,
        "text_extraction": {
            "character_count": len(extracted_text),
            "extracted_text": extracted_text[:MAX_TEXT_CHARACTERS],
            "truncated": len(extracted_text) > MAX_TEXT_CHARACTERS,
            "ocr_recommended": ocr_recommended,
            "ocr_used": ocr_used,
            "ocr_pages_processed": ocr_pages_processed,
            "extraction_method": "ocr" if ocr_used else "native",
        },
        "message": "PDF validation and inspection successful.",
    }


# --------------------------------------------------
# Format-agnostic file inspection (delegates to inspect_pdf for PDFs)
# --------------------------------------------------

def inspect_file(file_bytes: bytes, filename: str) -> dict:
    """Inspect any supported file format. PDFs use the existing mature pipeline."""
    file_type = detect_file_type(file_bytes, filename)

    if file_type == "pdf":
        result = inspect_pdf(file_bytes)
        result["mime_type"] = "application/pdf"
        return result

    result = inspect_non_pdf_file(file_bytes, filename)
    return result


# --------------------------------------------------
# Blockchain verification helper
# --------------------------------------------------

def check_blockchain_credential(sha256_hash: str) -> dict:
    """
    Check whether a PDF's SHA-256 hash is registered, active, or revoked.
    This is a read-only blockchain call.
    """
    try:
        status_info = blockchain_service.get_credential_status(sha256_hash)
        is_valid = status_info["valid"]
        is_revoked = status_info["revoked"]
        is_registered = status_info["registered"]

        if is_valid:
            message = "Credential is registered and active on Ethereum Sepolia"
        elif is_revoked:
            message = "Credential has been revoked on Ethereum Sepolia"
        else:
            message = "Credential is not registered on the blockchain"

        return {
            "checked": True,
            "valid": is_valid,
            "registered": is_registered,
            "revoked": is_revoked,
            "issuer": status_info.get("issuer"),
            "message": message,
        }

    except Exception:
        logger.exception("Blockchain credential verification failed")

        return {
            "checked": False,
            "valid": None,
            "registered": None,
            "revoked": None,
            "issuer": None,
            "message": "Blockchain verification is currently unavailable.",
        }


# --------------------------------------------------
# PDF validation + blockchain verification
# --------------------------------------------------

@app.post("/api/credentials/validate")
async def validate_certificate(
    file: UploadFile = File(...),
):
    """
    Inspect an uploaded file and check its SHA-256 hash against the blockchain.

    Supports PDF, DOCX, images, and plain text files.
    This endpoint never registers a credential automatically.
    """

    try:
        filename = file.filename or ""

        # Block dangerous executable extensions
        if is_denied_extension(filename):
            raise HTTPException(
                status_code=400,
                detail="Executable files are not allowed. Upload a document, image, or text file.",
            )

        # Read in chunks to enforce the size limit.
        chunks = []
        total_size = 0

        while True:
            chunk = await file.read(CHUNK_SIZE)

            if not chunk:
                break

            total_size += len(chunk)

            if total_size > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail="File too large. Maximum allowed size is 10 MB.",
                )

            chunks.append(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty.",
            )

        file_bytes = b"".join(chunks)

        safe_filename = filename.replace("\\", "/").split("/")[-1]

        try:
            pinata_result = await run_in_threadpool(
                pin_file_to_pinata,
                file_bytes,
                safe_filename,
            )
        except RuntimeError as exc:
            logger.warning("Pinata upload failed during validation: %s", exc)
            pinata_result = {
                "storage": "pinata_unavailable",
                "error": str(exc),
            }

        # Step 1: Inspect file and calculate its hash.
        result = await run_in_threadpool(
            inspect_file,
            file_bytes,
            safe_filename,
        )

        # Step 2: Verify the hash against the deployed smart contract.
        blockchain_result = await run_in_threadpool(
            check_blockchain_credential,
            result["sha256"],
        )

        return {
            "status": "success",
            "filename": safe_filename,
            "validation": result,
            "blockchain": blockchain_result,
            "ipfs": pinata_result,
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Unexpected certificate validation failure")
        raise HTTPException(
            status_code=500,
            detail="Certificate validation failed unexpectedly.",
        )

    finally:
        await file.close()
