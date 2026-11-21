"""
Bulk resume processing service for recruiters.
Downloads resumes from links, caches in memory, and scores against JD.
"""

import asyncio
import hashlib
import logging
import os
from datetime import datetime, timezone
from io import BytesIO
from typing import Any, Dict, List

import pandas as pd
import requests
from fastapi.concurrency import run_in_threadpool

from app.cache import cache
from app.resume_scorer_custom import score_resume_against_jd

# Link fetching configuration
LINK_MAX_BYTES = int(os.getenv("LINK_MAX_BYTES", "10485760"))
LINK_CONNECT_TIMEOUT = int(os.getenv("LINK_CONNECT_TIMEOUT", "5"))
LINK_READ_TIMEOUT = int(os.getenv("LINK_READ_TIMEOUT", "15"))
LINK_FETCH_MODE = os.getenv("LINK_FETCH_MODE", "open")
LINK_ALLOWED_HOSTS = os.getenv("LINK_ALLOWED_HOSTS", "")


def is_allowed_host(hostname: str, allowed_hosts: str) -> bool:
    """Check if hostname is in allowed hosts list (supports wildcards)."""
    if not allowed_hosts:
        return False

    hosts = [h.strip() for h in allowed_hosts.split(",") if h.strip()]
    hostname_lower = hostname.lower()

    for allowed in hosts:
        allowed_lower = allowed.lower()
        if allowed_lower.startswith("*."):
            # Wildcard subdomain match
            domain = allowed_lower[2:]
            if hostname_lower.endswith(domain) or hostname_lower == domain:
                return True
        elif hostname_lower == allowed_lower:
            return True

    return False

logger = logging.getLogger("blockintel.bulk_processor")

# Maximum concurrent resume downloads
MAX_CONCURRENT_DOWNLOADS = 5

# Maximum resumes to process in one batch
MAX_BATCH_SIZE = 50


# --------------------------------------------------
# Excel parsing
# --------------------------------------------------

def parse_resume_links_from_excel(file_bytes: bytes, filename: str) -> List[Dict[str, str]]:
    """
    Parse Excel file containing resume links.

    Expected columns:
    - 'name' or 'candidate_name' or 'candidate': Candidate identifier
    - 'resume_url' or 'url' or 'link': Resume download link
    - Optional: 'email', 'phone', etc.

    Returns:
        List of dicts with 'identifier' and 'url' keys
    """
    try:
        # Try to read Excel file
        if filename.endswith('.xlsx') or filename.endswith('.xls'):
            df = pd.read_excel(BytesIO(file_bytes))
        elif filename.endswith('.csv'):
            df = pd.read_csv(BytesIO(file_bytes))
        else:
            raise ValueError(f"Unsupported file format: {filename}")

        # Normalize column names
        df.columns = df.columns.str.lower().str.strip()

        # Find the name column
        name_col = None
        for col in ['name', 'candidate_name', 'candidate', 'full_name', 'applicant']:
            if col in df.columns:
                name_col = col
                break

        if name_col is None:
            raise ValueError(
                "Excel file must have a column named 'name', 'candidate_name', "
                "or 'candidate' for candidate identification"
            )

        # Find the URL column
        url_col = None
        for col in ['resume_url', 'url', 'link', 'resume_link', 'resume']:
            if col in df.columns:
                url_col = col
                break

        if url_col is None:
            raise ValueError(
                "Excel file must have a column named 'resume_url', 'url', "
                "or 'link' for resume links"
            )

        # Extract data
        resumes = []
        for idx, row in df.iterrows():
            name = str(row[name_col]).strip() if pd.notna(row[name_col]) else f"Candidate_{idx+1}"
            url = str(row[url_col]).strip() if pd.notna(row[url_col]) else ""

            if not url or url.lower() in ['nan', 'none', '']:
                logger.warning(f"Skipping row {idx+1}: missing URL for {name}")
                continue

            if not url.startswith(('http://', 'https://')):
                logger.warning(f"Skipping row {idx+1}: invalid URL for {name}")
                continue

            resumes.append({
                "identifier": name,
                "url": url,
                "row_number": idx + 2,  # Excel row (1-indexed + header)
            })

        logger.info(f"Parsed {len(resumes)} resume links from {filename}")
        return resumes

    except Exception as exc:
        logger.exception(f"Failed to parse Excel file: {exc}")
        raise ValueError(f"Failed to parse Excel file: {exc}")


# --------------------------------------------------
# URL conversion helpers
# --------------------------------------------------

def convert_google_drive_url(url: str) -> str:
    """
    Convert Google Drive sharing URL to direct download URL.

    Handles formats:
    - https://drive.google.com/file/d/FILE_ID/view
    - https://drive.google.com/open?id=FILE_ID
    - https://drive.google.com/uc?id=FILE_ID

    Returns direct download URL or original URL if not a Drive link.
    """
    import re
    from urllib.parse import urlparse, parse_qs

    # Pattern 1: /file/d/FILE_ID/
    match = re.search(r'/file/d/([a-zA-Z0-9_-]+)', url)
    if match:
        file_id = match.group(1)
        return f'https://drive.google.com/uc?export=download&id={file_id}'

    # Pattern 2: ?id=FILE_ID
    match = re.search(r'[?&]id=([a-zA-Z0-9_-]+)', url)
    if match:
        file_id = match.group(1)
        return f'https://drive.google.com/uc?export=download&id={file_id}'

    # Already a direct download URL
    if 'drive.google.com/uc' in url and 'export=download' in url:
        return url

    return url


# --------------------------------------------------
# Resume downloading
# --------------------------------------------------

def download_resume_from_url(url: str, identifier: str) -> Dict[str, Any]:
    """
    Download a resume from a URL with SSRF protection.

    Returns dict with:
    - success: bool
    - text: extracted text (if successful)
    - error: error message (if failed)
    - identifier: candidate identifier
    - url: original URL
    - cached_key: cache key for the PDF bytes
    """
    from app.main import inspect_file

    try:
        # Convert Google Drive URLs to direct download links
        original_url = url
        url = convert_google_drive_url(url)
        if url != original_url:
            logger.info(f"Converted Google Drive URL for {identifier}: {original_url} -> {url}")

        # Parse URL
        from urllib.parse import urlparse
        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS URLs are allowed")

        # SSRF protection: Check allowed hosts
        if LINK_FETCH_MODE == "allowlist" and LINK_ALLOWED_HOSTS:
            if not is_allowed_host(parsed.hostname, LINK_ALLOWED_HOSTS):
                raise ValueError(
                    f"Host {parsed.hostname} is not in the allowlist. "
                    f"Update LINK_ALLOWED_HOSTS in backend/.env"
                )

        # Download the file
        response = requests.get(
            url,
            timeout=(LINK_CONNECT_TIMEOUT, LINK_READ_TIMEOUT),
            stream=True,
            allow_redirects=True,
            headers={
                "User-Agent": "BlockIntel-ResumeScorer/1.0",
            },
        )

        response.raise_for_status()

        # Check content length
        content_length = response.headers.get("content-length")
        if content_length and int(content_length) > LINK_MAX_BYTES:
            raise ValueError(
                f"Resume file too large: {content_length} bytes "
                f"(max {LINK_MAX_BYTES})"
            )

        # Download content
        file_bytes = b""
        for chunk in response.iter_content(chunk_size=8192):
            file_bytes += chunk
            if len(file_bytes) > LINK_MAX_BYTES:
                raise ValueError(
                    f"Resume file exceeds size limit of {LINK_MAX_BYTES} bytes"
                )

        # Extract filename from URL or Content-Disposition
        filename = parsed.path.split("/")[-1] or "resume.pdf"
        content_disp = response.headers.get("Content-Disposition", "")
        if "filename=" in content_disp:
            filename = content_disp.split("filename=")[-1].strip('"\'')

        # Cache the resume bytes
        resume_hash = hashlib.sha256(file_bytes).hexdigest()
        cache_key = f"bulk_resume_{resume_hash}"
        cache.set(cache_key, file_bytes)

        logger.info(f"Downloaded resume for {identifier}: {len(file_bytes)} bytes")

        # Extract text using existing inspect_file function
        inspection = inspect_file(file_bytes, filename)
        extracted_text = inspection["text_extraction"]["extracted_text"]

        # Log extraction results for debugging
        logger.info(
            f"Resume for {identifier}: extracted {len(extracted_text)} characters "
            f"from {len(file_bytes)} bytes ({filename})"
        )
        if extracted_text:
            # Log first 200 chars as sample
            sample = extracted_text[:200].replace('\n', ' ').replace('\r', ' ')
            logger.debug(f"Text sample from {identifier}: {sample}...")
        else:
            logger.warning(f"No text extracted from resume for {identifier}")

        return {
            "success": True,
            "identifier": identifier,
            "url": original_url,
            "filename": filename,
            "text": extracted_text,
            "cached_key": cache_key,
            "size_bytes": len(file_bytes),
        }

    except Exception as exc:
        logger.error(f"Failed to download resume for {identifier} from {url}: {exc}")
        return {
            "success": False,
            "identifier": identifier,
            "url": url,
            "error": str(exc),
            "text": "",
        }


async def download_resumes_batch(resume_links: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """
    Download multiple resumes concurrently.

    Args:
        resume_links: List of dicts with 'identifier' and 'url'

    Returns:
        List of download results
    """
    # Limit concurrent downloads
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_DOWNLOADS)

    async def download_with_semaphore(link):
        async with semaphore:
            return await run_in_threadpool(
                download_resume_from_url,
                link["url"],
                link["identifier"]
            )

    results = await asyncio.gather(
        *[download_with_semaphore(link) for link in resume_links],
        return_exceptions=True
    )

    # Handle exceptions
    processed_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            processed_results.append({
                "success": False,
                "identifier": resume_links[i]["identifier"],
                "url": resume_links[i]["url"],
                "error": str(result),
                "text": "",
            })
        else:
            processed_results.append(result)

    return processed_results


# --------------------------------------------------
# Bulk resume scoring
# --------------------------------------------------

async def process_bulk_resumes(
    excel_bytes: bytes,
    excel_filename: str,
    jd_text: str,
) -> Dict[str, Any]:
    """
    Process bulk resumes from Excel file against a JD.

    Workflow:
    1. Parse Excel to extract resume links
    2. Download resumes from URLs (with caching)
    3. Score each resume against the JD
    4. Return sorted results

    Args:
        excel_bytes: Excel file content
        excel_filename: Excel filename
        jd_text: Job description text

    Returns:
        Dict with:
        - total_resumes: int
        - successful_downloads: int
        - failed_downloads: int
        - scores: List of scored resumes
        - errors: List of error messages
    """
    try:
        # Parse Excel file
        resume_links = parse_resume_links_from_excel(excel_bytes, excel_filename)

        if not resume_links:
            raise ValueError("No valid resume links found in Excel file")

        if len(resume_links) > MAX_BATCH_SIZE:
            raise ValueError(
                f"Too many resumes in batch. Maximum is {MAX_BATCH_SIZE}, "
                f"found {len(resume_links)}"
            )

        logger.info(f"Processing {len(resume_links)} resumes against JD")

        # Download resumes
        download_results = await download_resumes_batch(resume_links)

        successful_downloads = [r for r in download_results if r["success"]]
        failed_downloads = [r for r in download_results if not r["success"]]

        logger.info(
            f"Downloaded {len(successful_downloads)} resumes successfully, "
            f"{len(failed_downloads)} failed"
        )

        # Score resumes against JD
        resumes_to_score = [
            {
                "identifier": r["identifier"],
                "text": r["text"],
                "filename": r.get("filename", ""),
                "url": r["url"],
            }
            for r in successful_downloads
        ]

        # Run scoring in thread pool
        from app.resume_scorer_custom import score_multiple_resumes
        scores = await run_in_threadpool(
            score_multiple_resumes,
            resumes_to_score,
            jd_text
        )

        # Compile results
        return {
            "total_resumes": len(resume_links),
            "successful_downloads": len(successful_downloads),
            "failed_downloads": len(failed_downloads),
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "scores": scores,
            "errors": [
                {
                    "identifier": r["identifier"],
                    "url": r["url"],
                    "error": r["error"],
                }
                for r in failed_downloads
            ],
        }

    except Exception as exc:
        logger.exception(f"Bulk resume processing failed: {exc}")
        raise
