import hashlib
import ipaddress
import logging
import os
import re
import socket
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from urllib.parse import parse_qs, urljoin, urlparse

from dotenv import load_dotenv
import fitz  # PyMuPDF
import requests

from app.cache import cache, make_cache_key

load_dotenv()

logger = logging.getLogger("blockintel.links")

MAX_BYTES = int(os.getenv("LINK_MAX_BYTES", str(10 * 1024 * 1024)))
CONNECT_TIMEOUT = float(os.getenv("LINK_CONNECT_TIMEOUT", "5"))
READ_TIMEOUT = float(os.getenv("LINK_READ_TIMEOUT", "15"))
MAX_REDIRECTS = 5

DEFAULT_ALLOWED_HOSTS = [
    "*.google.com",
    "drive.google.com",
    "docs.google.com",
    "*.googleusercontent.com",
    "drive.usercontent.google.com",
    "*.credly.com",
    "*.credential.net",
    "*.accredible.com",
    "*.coursera.org",
    "*.udemy.com",
    "*.edx.org",
    "*.linkedin.com",
    "*.amazonaws.com",
    "*.cloudfront.net",
    "*.github.io",
    "*.githubusercontent.com",
    "github.com",
    "raw.githubusercontent.com",
    "*.pinata.cloud",
    "gateway.pinata.cloud",
    "ipfs.io",
    "dropbox.com",
    "*.dropbox.com",
    "*.dropboxusercontent.com",
]


class UnsafeURLError(ValueError):
    """Raised when a URL fails SSRF validation."""


def transform_to_direct_download_url(url: str) -> str:
    """Transform viewer URLs (Google Drive, Dropbox, GitHub) into direct file download URLs."""
    # Google Drive view links: /file/d/<id>/view or /open?id=<id> or /uc?id=<id>
    gdrive_match = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?.*?id=)([a-zA-Z0-9_-]+)", url)
    if gdrive_match:
        file_id = gdrive_match.group(1)
        return f"https://drive.google.com/uc?export=download&id={file_id}"

    # Dropbox: dl=0 -> dl=1
    if "dropbox.com" in url:
        if "dl=0" in url:
            return url.replace("dl=0", "dl=1")
        elif "dl=1" not in url:
            sep = "&" if "?" in url else "?"
            return f"{url}{sep}dl=1"
        return url

    # GitHub blob preview -> raw file
    if "github.com" in url and "/blob/" in url:
        return url.replace("github.com", "raw.githubusercontent.com").replace("/blob/", "/")

    return url


def _host_is_allowed(host: str) -> bool:
    fetch_mode = os.getenv("LINK_FETCH_MODE", "open").strip().lower()
    if fetch_mode != "allowlist":
        return True

    raw_hosts = os.getenv("LINK_ALLOWED_HOSTS", "")
    allowed_list = [h.strip().lower() for h in raw_hosts.split(",") if h.strip()] if raw_hosts else DEFAULT_ALLOWED_HOSTS

    host = host.lower().rstrip(".")
    for allowed in allowed_list:
        if allowed.startswith("*."):
            suffix = allowed[2:]
            if host == suffix or host.endswith("." + suffix):
                return True
        elif host == allowed:
            return True

    return False


def _validate_resolved_ips(host: str) -> None:
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise UnsafeURLError(f"Could not resolve host: {host}") from exc

    if not infos:
        raise UnsafeURLError(f"Could not resolve host: {host}")

    for info in infos:
        address = info[4][0]
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            raise UnsafeURLError(f"Invalid resolved address for {host}: {address}")

        if not ip.is_global:
            raise UnsafeURLError(f"Refusing to fetch non-public address: {address}")


def validate_url(url: str) -> str:
    """Validate a URL before fetching. Returns the validated URL."""

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise UnsafeURLError("Only http and https links are allowed")

    if parsed.username or parsed.password:
        raise UnsafeURLError("Credentials in URLs are not allowed")

    host = parsed.hostname
    if not host:
        raise UnsafeURLError("URL has no hostname")

    if not _host_is_allowed(host):
        raise UnsafeURLError(f"Host '{host}' is not in the certificate link allowlist")

    _validate_resolved_ips(host)
    return url


def _fetch_certificate_file(url: str) -> tuple[bytes, str, str, Optional[str]]:
    """Fetch a certificate file with manual redirect validation, session handling, and a hard size cap."""

    current_url = url
    session = requests.Session()

    for _ in range(MAX_REDIRECTS + 1):
        validate_url(current_url)

        response = session.get(
            current_url,
            stream=True,
            allow_redirects=False,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={"User-Agent": "BlockIntel-Certificate-Verifier/2.0 (compatible; Mozilla/5.0)"},
        )

        location = response.headers.get("Location")
        if response.status_code in (301, 302, 303, 307, 308) and location:
            response.close()
            current_url = urljoin(current_url, location)
            continue

        if response.status_code >= 400:
            response.close()
            raise RuntimeError(f"Link returned HTTP {response.status_code}")

        content_disposition = response.headers.get("Content-Disposition", "")
        extracted_name = None
        if content_disposition:
            fn_match = re.search(
                r'filename\*?=(?:UTF-8\'\')?["\']?([^"\';\r\n]+)["\']?',
                content_disposition,
                re.IGNORECASE,
            )
            if fn_match:
                extracted_name = os.path.basename(fn_match.group(1).strip())

        content_type = response.headers.get("Content-Type", "").lower()
        chunks = []
        total = 0

        try:
            for chunk in response.iter_content(chunk_size=8192):
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_BYTES:
                    raise RuntimeError("Linked certificate exceeds the 10 MB limit")
                chunks.append(chunk)
        finally:
            response.close()

        file_bytes = b"".join(chunks)
        if not file_bytes:
            raise RuntimeError("Linked file is empty")

        # Check if Google Drive returned a virus-scan confirmation HTML page
        if b"uc-download-link" in file_bytes or (b"confirm=" in file_bytes and b"Google Drive" in file_bytes):
            confirm_match = re.search(r"confirm=([0-9a-zA-Z_]+)", file_bytes.decode("utf-8", errors="ignore"))
            id_match = re.search(r"id=([0-9a-zA-Z_-]+)", current_url)
            if confirm_match and id_match:
                current_url = f"https://drive.google.com/uc?export=download&confirm={confirm_match.group(1)}&id={id_match.group(1)}"
                continue

        return file_bytes, current_url, content_type, extracted_name

    raise RuntimeError("Too many redirects while following the certificate link")


def _render_thumbnail(file_bytes: bytes, content_type: str = "") -> Optional[bytes]:
    """Render a thumbnail preview: supports PDF (via PyMuPDF) and images (via Pillow)."""
    # Try as PDF first
    if b"%PDF-" in file_bytes[:1024]:
        try:
            with fitz.open(stream=file_bytes, filetype="pdf") as document:
                if document.page_count < 1:
                    return None
                page = document.load_page(0)
                pixmap = page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2), alpha=False)
                return pixmap.tobytes("png")
        except Exception:
            logger.debug("Could not render PDF preview", exc_info=True)
            return None

    # Try as image
    if "image" in content_type or any(
        file_bytes[:8].startswith(sig)
        for sig in (b"\x89PNG", b"\xff\xd8\xff", b"GIF87a", b"GIF89a", b"BM")
    ):
        try:
            from PIL import Image
            import io

            with Image.open(io.BytesIO(file_bytes)) as img:
                img.thumbnail((600, 400))
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                return buf.getvalue()
        except Exception:
            logger.debug("Could not render image preview", exc_info=True)
            return None

    return None


def _file_metadata(file_bytes: bytes) -> Dict[str, Any]:
    """Extract metadata from a file. Returns page count and title for PDFs."""
    if b"%PDF-" in file_bytes[:1024]:
        try:
            with fitz.open(stream=file_bytes, filetype="pdf") as document:
                return {
                    "pages": document.page_count,
                    "title": (document.metadata or {}).get("title"),
                }
        except Exception:
            pass
    return {"pages": None, "title": None}


def verify_link(url: str, user_id: str, blockchain_service: Any) -> Dict[str, Any]:
    """Download, cache, and blockchain-verify a single certificate link."""

    cache_key = make_cache_key(user_id, url)

    result: Dict[str, Any] = {
        "url": url,
        "final_url": None,
        "filename": None,
        "status": "fetch_failed",
        "message": "",
        "sha256": None,
        "registered": None,
        "revoked": None,
        "valid": None,
        "issuer": None,
        "preview_token": None,
        "metadata": {},
        "verified_at": datetime.now(timezone.utc),
    }

    try:
        direct_url = transform_to_direct_download_url(url)
        file_bytes, final_url, content_type, disp_filename = _fetch_certificate_file(direct_url)
        sha256 = hashlib.sha256(file_bytes).hexdigest()

        parsed_path = urlparse(final_url).path
        path_name = os.path.basename(parsed_path) if parsed_path else None
        filename = disp_filename or (path_name if path_name and path_name != "uc" else None) or "certificate"

        cache.set(cache_key, {
            "owner_user_id": user_id,
            "file_bytes": file_bytes,
            "filename": filename,
            "thumbnail": _render_thumbnail(file_bytes, content_type),
            "content_type": content_type,
            "sha256": sha256,
        })

        result.update({
            "final_url": final_url,
            "filename": filename,
            "sha256": sha256,
            "preview_token": cache_key,
            "metadata": _file_metadata(file_bytes),
        })

        try:
            status = blockchain_service.get_credential_status(sha256)
            if status["valid"]:
                status_name = "verified"
                message = "Credential is registered and active on Ethereum Sepolia"
            elif status["revoked"]:
                status_name = "revoked"
                message = "Credential has been revoked on Ethereum Sepolia"
            else:
                status_name = "unregistered"
                message = "Credential is not registered on the blockchain"

            result.update({
                "status": status_name,
                "message": message,
                "registered": bool(status["registered"]),
                "revoked": bool(status["revoked"]),
                "valid": bool(status["valid"]),
                "issuer": status.get("issuer"),
            })
        except Exception:
            logger.warning("Blockchain check failed for linked certificate %s", sha256, exc_info=True)
            result.update({
                "status": "unavailable",
                "message": "Blockchain verification is currently unavailable.",
            })

        return result

    except Exception as exc:
        logger.warning("Could not verify linked certificate %s: %s", url, exc)
        result["message"] = str(exc)
        return result
