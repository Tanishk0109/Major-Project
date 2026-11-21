import io
import zipfile
from unittest.mock import patch
from PIL import Image
from app.file_inspector import (
    detect_file_type,
    get_mime_type,
    is_denied_extension,
    inspect_non_pdf_file,
    _extract_text_from_docx,
    _extract_text_from_plain,
)
from app.link_verifier import _render_thumbnail, _file_metadata


def test_file_type_detection():
    # PDF magic bytes
    assert detect_file_type(b"%PDF-1.4 dummy", "sample.pdf") == "pdf"
    
    # PNG magic bytes
    assert detect_file_type(b"\x89PNG\r\n\x1a\n\x00\x00", "photo.png") == "png"

    # JPEG magic bytes
    assert detect_file_type(b"\xff\xd8\xff\xe0", "image.jpg") == "jpg"

    # Plain text by extension
    assert detect_file_type(b"Hello world text", "notes.txt") == "txt"

    # Denied extension check
    assert is_denied_extension("malware.exe") is True
    assert is_denied_extension("script.bat") is True
    assert is_denied_extension("file.pdf") is False
    assert is_denied_extension("file.docx") is False


def test_mime_type():
    assert get_mime_type("pdf") == "application/pdf"
    assert get_mime_type("png") == "image/png"
    assert "wordprocessingml" in get_mime_type("docx")
    assert get_mime_type("unknown_fmt") == "application/octet-stream"


def test_plain_text_inspection():
    text_content = (
        "Student Name: Alice Johnson\n"
        "Degree: Bachelor of Technology\n"
        "Branch: Computer Science\n"
        "Institution: Siddaganga Institute of Technology\n"
        "Certificate ID: SIT-2026-CS-001\n"
        "Skills: Python, React, FastAPI\n"
        "Portfolio: https://alice.dev/cert.png"
    )
    raw_bytes = text_content.encode("utf-8")
    result = inspect_non_pdf_file(raw_bytes, "resume.txt")

    assert result["valid"] is True
    assert result["file_type"] == "TXT"
    assert result["credential_fields"]["student_name"] == "Alice Johnson"
    assert result["credential_fields"]["degree"] == "Bachelor of Technology"
    assert len(result["detected_links"]) >= 1
    assert result["detected_links"][0]["url"] == "https://alice.dev/cert.png"


def test_docx_xml_fallback_extraction():
    # Create in-memory docx zip with document.xml
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        doc_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body>'
            '<w:p><w:r><w:t>Student Name: Bob Smith</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>Degree: Master of Science in Data Science</w:t></w:r></w:p>'
            '</w:body>'
            '</w:document>'
        )
        z.writestr("word/document.xml", doc_xml)
    
    docx_bytes = buf.getvalue()
    text, success = _extract_text_from_docx(docx_bytes)
    assert success is True
    assert "Student Name: Bob Smith" in text
    assert "Master of Science in Data Science" in text


def test_image_thumbnail_rendering():
    # Create a small valid PNG in memory
    buf = io.BytesIO()
    img = Image.new("RGB", (100, 100), color="blue")
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    thumb = _render_thumbnail(png_bytes, content_type="image/png")
    assert thumb is not None
    assert thumb.startswith(b"\x89PNG")
