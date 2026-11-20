"""
Format-agnostic file inspection for BlockIntel.

Detects file type, extracts text using the appropriate strategy,
computes SHA-256 from raw bytes, and extracts credential fields and links.
PDF files are routed to the existing mature inspect_pdf() pipeline.
"""

import hashlib
import io
import logging
import os
from typing import Optional

from PIL import Image

from app.credential_extractor import extract_credential_fields
from app.link_extractor import deduplicate_links, extract_urls_from_text


logger = logging.getLogger("blockintel")

MAX_TEXT_CHARACTERS = 12000
MAX_DETECTED_LINKS = int(os.getenv("RESUME_MAX_LINKS", "20"))


# --------------------------------------------------
# File type detection
# --------------------------------------------------

MAGIC_SIGNATURES = [
    (b"%PDF-", "pdf"),
    (b"PK\x03\x04", "zip"),      # ZIP-based: DOCX, XLSX, PPTX, etc.
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\xff\xd8\xff", "jpg"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
    (b"II*\x00", "tiff"),
    (b"MM\x00*", "tiff"),
    (b"BM", "bmp"),
]

DENIED_EXTENSIONS = {
    ".exe", ".dll", ".bat", ".cmd", ".sh", ".com", ".msi",
    ".scr", ".pif", ".vbs", ".wsf", ".ps1", ".sys", ".drv",
}

MIME_MAP = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "doc": "application/msword",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "gif": "image/gif",
    "tiff": "image/tiff",
    "bmp": "image/bmp",
    "txt": "text/plain",
    "md": "text/markdown",
    "csv": "text/csv",
    "rtf": "application/rtf",
    "zip": "application/zip",
}

IMAGE_TYPES = {"png", "jpg", "jpeg", "gif", "tiff", "bmp"}
TEXT_TYPES = {"txt", "md", "csv", "text", "log", "json", "xml", "html"}


def detect_file_type(file_bytes: bytes, filename: str) -> str:
    """Detect file type from magic bytes, falling back to file extension."""

    header = file_bytes[:16]

    for signature, file_type in MAGIC_SIGNATURES:
        if header[: len(signature)] == signature:
            # ZIP-based formats: check extension to distinguish DOCX/XLSX/PPTX
            if file_type == "zip":
                ext = os.path.splitext(filename)[1].lower()
                if ext in (".docx", ".xlsx", ".pptx"):
                    return ext.lstrip(".")
                return "zip"
            return file_type

    # Fall back to extension
    ext = os.path.splitext(filename)[1].lower()
    if ext:
        return ext.lstrip(".")

    return "unknown"


def get_mime_type(file_type: str) -> str:
    """Map detected file type to a MIME type string."""
    return MIME_MAP.get(file_type, "application/octet-stream")


def is_denied_extension(filename: str) -> bool:
    """Check whether the filename has a blocked executable extension."""
    ext = os.path.splitext(filename)[1].lower()
    return ext in DENIED_EXTENSIONS


# --------------------------------------------------
# Text extraction strategies (non-PDF)
# --------------------------------------------------

def _extract_text_from_image(file_bytes: bytes) -> tuple[str, bool]:
    """Extract text from an image file using Tesseract OCR."""
    try:
        import pytesseract

        with Image.open(io.BytesIO(file_bytes)) as image:
            text = pytesseract.image_to_string(image, lang="eng")
        return text.strip(), True
    except Exception:
        logger.warning("Image OCR extraction failed", exc_info=True)
        return "", False


def _extract_text_from_docx(file_bytes: bytes) -> tuple[str, bool]:
    """Extract paragraph text from a DOCX file using python-docx or standard library zipfile+xml."""
    try:
        import docx

        document = docx.Document(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs).strip(), True
    except Exception:
        pass

    try:
        import xml.etree.ElementTree as ET
        import zipfile

        with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
            xml_content = z.read("word/document.xml")

        tree = ET.fromstring(xml_content)
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        paragraphs = []
        for p in tree.findall(".//w:p", ns):
            texts = [node.text for node in p.findall(".//w:t", ns) if node.text]
            if texts:
                paragraphs.append("".join(texts))
        return "\n\n".join(paragraphs).strip(), True
    except Exception:
        logger.warning("DOCX text extraction failed", exc_info=True)
        return "", False


def _extract_text_from_plain(file_bytes: bytes) -> tuple[str, bool]:
    """Read a plain-text file as UTF-8."""
    try:
        text = file_bytes.decode("utf-8", errors="replace")
        return text.strip(), True
    except Exception:
        return "", False


# --------------------------------------------------
# Main inspection entry point for non-PDF files
# --------------------------------------------------

def inspect_non_pdf_file(file_bytes: bytes, filename: str) -> dict:
    """
    Inspect a non-PDF file: detect type, extract text, compute SHA-256,
    and extract credential fields and links.
    """

    file_type = detect_file_type(file_bytes, filename)
    sha256_hash = hashlib.sha256(file_bytes).hexdigest()

    extracted_text = ""
    ocr_used = False
    extraction_method = "none"

    if file_type == "docx":
        extracted_text, success = _extract_text_from_docx(file_bytes)
        extraction_method = "docx_parser" if success else "none"

    elif file_type in IMAGE_TYPES:
        extracted_text, ocr_used = _extract_text_from_image(file_bytes)
        extraction_method = "ocr" if ocr_used else "none"

    elif file_type in TEXT_TYPES:
        extracted_text, success = _extract_text_from_plain(file_bytes)
        extraction_method = "native" if success else "none"

    # Extract credential fields if we managed to get text
    if extracted_text:
        credential_fields = extract_credential_fields(extracted_text)
    else:
        credential_fields = {
            "student_name": None,
            "institution_name": None,
            "degree": None,
            "branch": None,
            "certificate_number": None,
            "graduation_year": None,
            "skills_explicitly_mentioned": [],
            "extraction_status": {},
        }

    # Extract links from text (annotation links are PDF-only)
    detected_links = []
    if extracted_text:
        detected_links = deduplicate_links(
            extract_urls_from_text(extracted_text)
        )[:MAX_DETECTED_LINKS]

    return {
        "valid": True,
        "file_type": file_type.upper(),
        "mime_type": get_mime_type(file_type),
        "page_count": 1,
        "file_size_bytes": len(file_bytes),
        "sha256": sha256_hash,
        "metadata": {},
        "credential_fields": credential_fields,
        "detected_links": detected_links,
        "text_extraction": {
            "character_count": len(extracted_text),
            "extracted_text": extracted_text[:MAX_TEXT_CHARACTERS],
            "truncated": len(extracted_text) > MAX_TEXT_CHARACTERS,
            "ocr_recommended": False,
            "ocr_used": ocr_used,
            "ocr_pages_processed": 1 if ocr_used else 0,
            "extraction_method": extraction_method,
        },
        "message": f"{file_type.upper()} file inspection successful.",
    }
