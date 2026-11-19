import hashlib
import ipaddress
import logging
import os
import socket
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from urllib.parse import urljoin, urlparse

import fitz  # PyMuPDF
import requests

from app.cache import cache, make_cache_key


logger = logging.getLogger("blockintel.links")

MAX_BYTES = int(os.getenv("LINK_MAX_BYTES", str(10 * 1024 * 1024)))
CONNECT_TIMEOUT = float(os.getenv("LINK_CONNECT_TIMEOUT", "5"))
READ_TIMEOUT = float(os.getenv("LINK_READ_TIMEOUT", "15"))
MAX_REDIRECTS = 3
FETCH_MODE = os.getenv("LINK_FETCH_MODE", "allowlist").strip().lower()
ALLOWED_HOSTS = [
    host.strip().lower()
    for host in os.getenv("LINK_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]


class UnsafeURLError(ValueError):
    """Raised when a URL fails SSRF validation."""


def _host_is_allowed(host: str) -> bool:
    if FETCH_MODE != "allowlist":
        return True

    if not ALLOWED_HOSTS:
        return False

    host = host.lower().rstrip(".")
    for allowed in ALLOWED_HOSTS:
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


def _fetch_pdf(url: str) -> tuple[bytes, str, str]:
    """Fetch a PDF with manual redirect validation and a hard size cap."""

    current_url = url

    for _ in range(MAX_REDIRECTS + 1):
        validate_url(current_url)

        response = requests.get(
            current_url,
            stream=True,
            allow_redirects=False,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={"User-Agent": "BlockIntel-Certificate-Verifier/2.0"},
        )

        location = response.headers.get("Location")
        if response.status_code in (301, 302, 303, 307, 308) and location:
            response.close()
            current_url = urljoin(current_url, location)
            continue

        if response.status_code >= 400:
            response.close()
            raise RuntimeError(f"Link returned HTTP {response.status_code}")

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

        pdf_bytes = b"".join(chunks)
        if not pdf_bytes:
            raise RuntimeError("Linked file is empty")

        if b"%PDF-" not in pdf_bytes[:1024]:
            raise RuntimeError("Linked file is not a PDF document")

        return pdf_bytes, current_url, content_type

    raise RuntimeError("Too many redirects while following the certificate link")


def _render_thumbnail(pdf_bytes: bytes) -> Optional[bytes]:
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
            if document.page_count < 1:
                return None
            page = document.load_page(0)
            pixmap = page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2), alpha=False)
            return pixmap.tobytes("png")
    except Exception:
        logger.debug("Could not render certificate preview", exc_info=True)
        return None


def _pdf_metadata(pdf_bytes: bytes) -> Dict[str, Any]:
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
            return {
                "pages": document.page_count,
                "title": (document.metadata or {}).get("title"),
            }
    except Exception:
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
        pdf_bytes, final_url, content_type = _fetch_pdf(url)
        sha256 = hashlib.sha256(pdf_bytes).hexdigest()
        filename = os.path.basename(urlparse(final_url).path) or "certificate.pdf"

        cache.set(cache_key, {
            "owner_user_id": user_id,
            "pdf_bytes": pdf_bytes,
            "filename": filename,
            "thumbnail": _render_thumbnail(pdf_bytes),
            "content_type": content_type,
            "sha256": sha256,
        })

        result.update({
            "final_url": final_url,
            "filename": filename,
            "sha256": sha256,
            "preview_token": cache_key,
            "metadata": _pdf_metadata(pdf_bytes),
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
