"""Turn an uploaded file into sanitized document HTML.

Supported types are deliberate and small: `.txt`, `.md`, and `.docx`.
Word conversion keeps the headings, emphasis, and lists Mammoth can see.
Images and tables are dropped by the sanitizer, and the UI says so.
"""

import html
import re
from io import BytesIO
from pathlib import Path

import mammoth
import markdown

from app.errors import AppError
from app.sanitizer import sanitize_html

_PARAGRAPH_BREAK = re.compile(r"\n\s*\n")
# File signatures that must not be imported under a text extension.
_DISGUISED_PREFIXES = (b"%PDF", b"PK", b"\x89PNG", b"\xff\xd8\xff", b"GIF8")


def assert_payload_matches_extension(filename: str, payload: bytes) -> None:
    """Refuse a file whose bytes disagree with the extension.

    `.docx` is a ZIP package, so it must start with `PK`. `.txt` and `.md`
    must be text: a PDF or image renamed to `.txt` is rejected here, before
    the converter runs.
    """

    suffix = Path(filename).suffix.lower()
    if suffix == ".docx":
        if not payload.startswith(b"PK"):
            raise AppError(
                415,
                "unsupported_type",
                "That file is not a Word document.",
            )
        return
    if suffix in {".txt", ".md"}:
        head = payload[:8]
        disguised = any(head.startswith(prefix) for prefix in _DISGUISED_PREFIXES)
        if b"\x00" in payload[:1024] or disguised:
            raise AppError(
                415,
                "unsupported_type",
                "That file does not look like text or Markdown.",
            )


def html_from_upload(filename: str, payload: bytes) -> str:
    """Convert a supported file to sanitized HTML.

    The caller has already checked the extension, the magic, and the size.
    """

    suffix = Path(filename).suffix.lower()
    try:
        if suffix == ".txt":
            return sanitize_html(_plain_text(payload))
        if suffix == ".md":
            return sanitize_html(_markdown(payload))
        if suffix == ".docx":
            return sanitize_html(_docx(payload))
    except AppError:
        raise
    except Exception as exc:
        raise AppError(
            422,
            "unreadable_file",
            "That file could not be read. Try a different .txt, .md, or .docx.",
        ) from exc
    raise ValueError(f"Unsupported extension {suffix!r}.")


def _plain_text(payload: bytes) -> str:
    text = payload.decode("utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    blocks = [block.strip("\n") for block in _PARAGRAPH_BREAK.split(text.strip()) if block.strip()]
    if not blocks:
        return "<p></p>"
    parts: list[str] = []
    for block in blocks:
        lines = "<br>".join(html.escape(line) for line in block.split("\n"))
        parts.append(f"<p>{lines}</p>")
    return "".join(parts)


def _markdown(payload: bytes) -> str:
    text = payload.decode("utf-8-sig", errors="replace")
    return str(markdown.markdown(text))


def _docx(payload: bytes) -> str:
    result = mammoth.convert_to_html(BytesIO(payload))
    return str(result.value)
