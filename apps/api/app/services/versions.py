"""Snapshot, list, and restore document versions.

A burst of autosaves inside `VERSION_COALESCE_SECONDS` updates the latest
row instead of inserting one snapshot per pause. Restore always writes
the current document first so the pre-restore state stays recoverable.
"""

import uuid
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.access import load_for_read
from app.constants import VERSION_COALESCE_SECONDS
from app.errors import AppError
from app.models import Document, DocumentVersion, User, utcnow


def record_snapshot(
    db: Session,
    document: Document,
    user: User,
    *,
    force: bool = False,
) -> DocumentVersion | None:
    """Store the document's current title and HTML as a version.

    Identical snapshots are skipped. A recent snapshot is rewritten in
    place unless `force` is set, which restore uses for the pre-restore
    copy.
    """

    latest = db.scalar(
        select(DocumentVersion)
        .where(DocumentVersion.document_id == document.id)
        .order_by(DocumentVersion.created_at.desc())
    )
    if (
        latest is not None
        and latest.title == document.title
        and latest.content_html == document.content_html
    ):
        return latest
    if (
        latest is not None
        and not force
        and latest.created_at > utcnow() - timedelta(seconds=VERSION_COALESCE_SECONDS)
    ):
        latest.title = document.title
        latest.content_html = document.content_html
        latest.created_by = user.id
        latest.created_at = utcnow()
        return latest
    row = DocumentVersion(
        document_id=document.id,
        title=document.title,
        content_html=document.content_html,
        created_by=user.id,
        author=user,
        document=document,
    )
    db.add(row)
    return row


def list_versions(db: Session, user: User, document_id: uuid.UUID) -> list[DocumentVersion]:
    """Newest snapshots first. Caller must already be allowed to read."""

    load_for_read(db, document_id, user)
    return list(
        db.scalars(
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .options(selectinload(DocumentVersion.author))
            .order_by(DocumentVersion.created_at.desc())
        ).all()
    )


def get_version(
    db: Session,
    user: User,
    document_id: uuid.UUID,
    version_id: uuid.UUID,
) -> DocumentVersion:
    """One snapshot, or 404 if the document or version is hidden."""

    load_for_read(db, document_id, user)
    row = db.scalar(
        select(DocumentVersion)
        .where(
            DocumentVersion.id == version_id,
            DocumentVersion.document_id == document_id,
        )
        .options(selectinload(DocumentVersion.author))
    )
    if row is None:
        raise AppError(404, "not_found", "Document not found.")
    return row


def restore_version(
    db: Session,
    user: User,
    document_id: uuid.UUID,
    version_id: uuid.UUID,
) -> Document:
    """Replace the live document with a snapshot. Owner or shared user."""

    document, _relationship = load_for_read(db, document_id, user)
    snapshot = get_version(db, user, document_id, version_id)
    record_snapshot(db, document, user, force=True)
    document.title = snapshot.title
    document.content_html = snapshot.content_html
    document.ydoc_state = None
    document.updated_at = utcnow()
    record_snapshot(db, document, user, force=True)
    db.commit()
    db.refresh(document)
    return document
