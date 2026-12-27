"""Import behaviors for `.txt`, `.md`, and `.docx`, plus rejected files.

A successful import creates a new document and an attachment record.
Disallowed types, oversized files, and payloads whose magic does not
match the extension are refused.
"""

from io import BytesIO

from docx import Document as DocxDocument
from fastapi.testclient import TestClient

from app.constants import MAX_UPLOAD_BYTES
from tests.helpers import AVA, sign_in


def _docx_bytes() -> bytes:
    document = DocxDocument()
    document.add_heading("Imported heading", level=1)
    paragraph = document.add_paragraph()
    run = paragraph.add_run("Bold word")
    run.bold = True
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_txt_import_becomes_a_document(client: TestClient) -> None:
    sign_in(client, AVA)

    response = client.post(
        "/api/documents/import",
        files={"file": ("notes.txt", b"First paragraph\n\nSecond paragraph", "text/plain")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "notes"
    assert "First paragraph" in body["content_html"]
    assert "Second paragraph" in body["content_html"]
    assert body["attachments"][0]["filename"] == "notes.txt"


def test_markdown_import_becomes_a_document(client: TestClient) -> None:
    sign_in(client, AVA)

    response = client.post(
        "/api/documents/import",
        files={"file": ("readme.md", b"# Title\n\nA **bold** line.", "text/markdown")},
    )

    assert response.status_code == 201
    html = response.json()["content_html"]
    assert "Title" in html
    assert "bold" in html


def test_docx_import_keeps_basic_formatting(client: TestClient) -> None:
    sign_in(client, AVA)

    response = client.post(
        "/api/documents/import",
        files={
            "file": (
                "brief.docx",
                _docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert response.status_code == 201
    html = response.json()["content_html"]
    assert "Imported heading" in html
    assert "Bold word" in html
    assert response.json()["attachments"][0]["filename"] == "brief.docx"


def test_pdf_import_is_rejected(client: TestClient) -> None:
    sign_in(client, AVA)

    response = client.post(
        "/api/documents/import",
        files={"file": ("notes.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )

    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_type"


def test_oversized_file_is_rejected(client: TestClient) -> None:
    sign_in(client, AVA)
    payload = b"a" * (MAX_UPLOAD_BYTES + 1)

    response = client.post(
        "/api/documents/import",
        files={"file": ("huge.txt", payload, "text/plain")},
    )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "file_too_large"


def test_extension_and_magic_must_agree(client: TestClient) -> None:
    sign_in(client, AVA)

    disguised_pdf = client.post(
        "/api/documents/import",
        files={"file": ("notes.txt", b"%PDF-1.4 not text", "text/plain")},
    )
    fake_docx = client.post(
        "/api/documents/import",
        files={"file": ("notes.docx", b"this is not a zip", "application/octet-stream")},
    )

    assert disguised_pdf.status_code == 415
    assert fake_docx.status_code == 415


def test_unreadable_docx_is_rejected(client: TestClient) -> None:
    sign_in(client, AVA)
    # ZIP magic, but not a Word package.
    payload = b"PK\x03\x04" + b"\x00" * 32

    response = client.post(
        "/api/documents/import",
        files={"file": ("broken.docx", payload, "application/octet-stream")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "unreadable_file"
