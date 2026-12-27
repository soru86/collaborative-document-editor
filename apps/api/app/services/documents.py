"""Document commands: create, update, share, import, and delete.

Access checks go through `app.access` so the 404-versus-403 rule stays
in one place. Callers are the HTTP routes, which already authenticated
the user.
"""

import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.access import load_for_owner, load_for_read
from app.constants import MAX_CONTENT_CHARS, MAX_TITLE_CHARS, MAX_UPLOAD_BYTES
from app.convert import assert_payload_matches_extension, html_from_upload
from app.errors import AppError
from app.models import Attachment, Document, DocumentShare, User, utcnow
from app.sanitizer import sanitize_html
from app.services.versions import record_snapshot
from app.settings import get_settings

# Last suffix wins: `notes.pdf.txt` is text, `notes.txt.pdf` is refused.
ALLOWED_EXTENSIONS: dict[str, str] = {
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def list_documents(db: Session, user: User) -> list[tuple[Document, str]]:
    """Owned and shared documents, newest edit first."""

    owned = db.scalars(
        select(Document)
        .where(Document.owner_id == user.id)
        .options(selectinload(Document.owner))
        .order_by(Document.updated_at.desc())
    ).all()
    shared = db.scalars(
        select(Document)
        .join(DocumentShare, DocumentShare.document_id == Document.id)
        .where(DocumentShare.user_id == user.id)
        .options(selectinload(Document.owner))
        .order_by(Document.updated_at.desc())
    ).all()
    rows: list[tuple[Document, str]] = [(doc, "owner") for doc in owned]
    rows.extend((doc, "shared") for doc in shared)
    rows.sort(key=lambda item: item[0].updated_at, reverse=True)
    return rows


def create_document(db: Session, user: User, title: str) -> Document:
    """Insert an empty document owned by `user`."""

    document = Document(title=title.strip(), content_html="<p></p>", owner_id=user.id, owner=user)
    db.add(document)
    db.flush()
    record_snapshot(db, document, user, force=True)
    db.commit()
    db.refresh(document)
    return document


def update_document(
    db: Session,
    user: User,
    document_id: uuid.UUID,
    title: str | None,
    content_html: str | None,
) -> Document:
    """Rename and/or replace HTML. Owner and shared users may both edit."""

    document, _relationship = load_for_read(db, document_id, user)
    if title is not None:
        document.title = title.strip()
    if content_html is not None:
        document.content_html = _clean_content(content_html)
    document.updated_at = utcnow()
    record_snapshot(db, document, user)
    db.commit()
    db.refresh(document)
    return document


def delete_document(db: Session, user: User, document_id: uuid.UUID) -> None:
    """Delete a document the caller owns, including stored uploads."""

    document = load_for_owner(db, document_id, user)
    directory = get_settings().upload_dir / str(document.id)
    db.delete(document)
    db.commit()
    if directory.exists():
        for child in directory.iterdir():
            child.unlink(missing_ok=True)
        directory.rmdir()


def grant_share(db: Session, owner: User, document_id: uuid.UUID, email: str) -> DocumentShare:
    """Give an existing user access. Only the owner may call this."""

    document = load_for_owner(db, document_id, owner)
    if email == owner.email:
        raise AppError(422, "cannot_share_self", "You already own this document.")
    recipient = db.scalar(select(User).where(User.email == email))
    if recipient is None:
        raise AppError(422, "user_not_found", "No user with that email.")
    existing = db.scalar(
        select(DocumentShare).where(
            DocumentShare.document_id == document.id,
            DocumentShare.user_id == recipient.id,
        )
    )
    if existing is not None:
        raise AppError(422, "already_shared", "That person already has access.")
    share = DocumentShare(
        document_id=document.id,
        user_id=recipient.id,
        user=recipient,
        document=document,
    )
    db.add(share)
    document.updated_at = utcnow()
    db.commit()
    db.refresh(share)
    return share


def revoke_share(db: Session, owner: User, document_id: uuid.UUID, user_id: uuid.UUID) -> None:
    """Remove one person's access. Only the owner may call this."""

    document = load_for_owner(db, document_id, owner)
    share = db.scalar(
        select(DocumentShare).where(
            DocumentShare.document_id == document.id,
            DocumentShare.user_id == user_id,
        )
    )
    if share is None:
        raise AppError(404, "not_found", "That person does not have access.")
    db.delete(share)
    document.updated_at = utcnow()
    db.commit()


def import_document(db: Session, user: User, filename: str, payload: bytes) -> Document:
    """Store the original file and a new document built from its contents."""

    safe_name = Path(filename).name
    suffix = Path(safe_name).suffix.lower()
    mime = ALLOWED_EXTENSIONS.get(suffix)
    if mime is None:
        raise AppError(
            415,
            "unsupported_type",
            "Use a .txt, .md, or .docx file. Other types are not imported.",
        )
    if len(payload) == 0:
        raise AppError(422, "empty_file", "That file is empty.")
    if len(payload) > MAX_UPLOAD_BYTES:
        raise AppError(413, "file_too_large", "Files must be 2 MB or smaller.")
    # Extension alone is not enough: a PDF renamed to .txt must still fail.
    assert_payload_matches_extension(safe_name, payload)

    title = Path(safe_name).stem.strip() or "Imported document"
    document = Document(
        title=title[:MAX_TITLE_CHARS],
        content_html=html_from_upload(safe_name, payload),
        owner_id=user.id,
        owner=user,
    )
    db.add(document)
    db.flush()
    path = _write_upload(document.id, safe_name, payload)
    db.add(
        Attachment(
            document_id=document.id,
            filename=safe_name,
            mime_type=mime,
            byte_size=len(payload),
            storage_path=str(path),
            document=document,
        )
    )
    record_snapshot(db, document, user, force=True)
    db.commit()
    db.refresh(document)
    return document


def _clean_content(raw: str) -> str:
    cleaned = sanitize_html(raw)
    if len(cleaned) > MAX_CONTENT_CHARS:
        raise AppError(422, "content_too_large", "That document is too large to save.")
    return cleaned


def _write_upload(document_id: uuid.UUID, filename: str, payload: bytes) -> Path:
    directory = get_settings().upload_dir / str(document_id)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    path.write_bytes(payload)
    return path
