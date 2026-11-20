import re
from typing import Any, Dict, List

import fitz  # PyMuPDF


URL_PATTERN = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>\"'`]+")
TRAILING_PUNCTUATION = ".,;:!?)]}'\"”’"


def normalize_url(raw: str) -> str | None:
    """Normalize a raw URL candidate into a fetchable http(s) URL."""

    if not isinstance(raw, str):
        return None

    candidate = raw.strip().strip("[](){}")
    while candidate and candidate[-1] in TRAILING_PUNCTUATION:
        candidate = candidate[:-1]

    if not candidate:
        return None

    if candidate.lower().startswith("www."):
        candidate = "https://" + candidate

    parsed = candidate.lower()
    if not parsed.startswith(("http://", "https://")):
        return None

    return candidate


def extract_urls_from_text(text: str) -> List[Dict[str, Any]]:
    """Find URL candidates in native or OCR-extracted document text."""

    links: List[Dict[str, Any]] = []

    for match in URL_PATTERN.finditer(text or ""):
        raw = match.group(0)
        normalized = normalize_url(raw)
        if not normalized:
            continue

        start = max(0, match.start() - 60)
        end = min(len(text), match.end() + 60)
        context = text[start:end].replace("\n", " ").strip()

        links.append({
            "url": normalized,
            "original": raw,
            "source": "text",
            "context": context,
        })

    return links


def extract_annotation_links(document: fitz.Document) -> List[Dict[str, Any]]:
    """Find clickable URI annotations in a PDF (often missed by text extraction)."""

    links: List[Dict[str, Any]] = []

    for page_index in range(document.page_count):
        page = document.load_page(page_index)

        for link in page.get_links() or []:
            uri = link.get("uri")
            if not uri:
                continue

            normalized = normalize_url(str(uri))
            if not normalized:
                continue

            links.append({
                "url": normalized,
                "original": str(uri),
                "source": "annotation",
                "context": f"PDF annotation on page {page_index + 1}",
            })

    return links


def deduplicate_links(links: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Deduplicate by normalized URL, preferring annotation-sourced links."""

    seen: Dict[str, Dict[str, Any]] = {}

    for link in links:
        url = link["url"]
        existing = seen.get(url)
        if existing is None:
            seen[url] = dict(link)
            continue

        if link.get("source") == "annotation" and existing.get("source") != "annotation":
            seen[url] = dict(link)

    return list(seen.values())
