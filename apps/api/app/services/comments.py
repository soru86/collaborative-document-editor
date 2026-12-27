"""Comment threads on a document the caller can already read.

Bodies are stored as plain text. A reply may only attach to a top-level
comment on the same document. The author or the owner may delete.
"""

import uuid

import nh3
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.access import load_for_read
from app.errors import AppError
from app.models import DocumentComment, User, utcnow


def _plain_body(raw: str) -> str:
    """Drop markup so a comment cannot carry HTML into the panel."""

    cleaned = nh3.clean(raw, tags=set(), attributes={}).strip()
    if not cleaned:
        raise AppError(422, "empty_comment", "Enter a comment.")
    return cleaned


def list_comments(db: Session, user: User, document_id: uuid.UUID) -> list[DocumentComment]:
    """Oldest first so a thread reads top to bottom."""

    load_for_read(db, document_id, user)
    return list(
        db.scalars(
            select(DocumentComment)
            .where(DocumentComment.document_id == document_id)
            .options(selectinload(DocumentComment.author))
            .order_by(DocumentComment.created_at.asc())
        ).all()
    )


def create_comment(
    db: Session,
    user: User,
    document_id: uuid.UUID,
    body: str,
    parent_id: uuid.UUID | None,
) -> DocumentComment:
    """Add a comment or a one-level reply."""

    document, _relationship = load_for_read(db, document_id, user)
    if parent_id is not None:
        parent = db.get(DocumentComment, parent_id)
        if parent is None or parent.document_id != document.id:
            raise AppError(404, "not_found", "Document not found.")
        if parent.parent_id is not None:
            raise AppError(422, "nested_reply", "Reply to the original comment.")
    row = DocumentComment(
        document_id=document.id,
        author_id=user.id,
        parent_id=parent_id,
        body=_plain_body(body),
        author=user,
        document=document,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def set_resolved(
    db: Session,
    user: User,
    document_id: uuid.UUID,
    comment_id: uuid.UUID,
    resolved: bool,
) -> DocumentComment:
    """Resolve or reopen a comment. Owner or shared user."""

    load_for_read(db, document_id, user)
    row = _load_comment(db, document_id, comment_id)
    row.resolved_at = utcnow() if resolved else None
    db.commit()
    db.refresh(row)
    return row


def delete_comment(
    db: Session,
    user: User,
    document_id: uuid.UUID,
    comment_id: uuid.UUID,
) -> None:
    """Delete a comment. Author or owner; other collaborators get 403."""

    document, relationship = load_for_read(db, document_id, user)
    row = _load_comment(db, document_id, comment_id)
    if row.author_id != user.id and relationship != "owner":
        raise AppError(403, "forbidden", "Only the author or the owner can delete that.")
    db.delete(row)
    db.commit()


def _load_comment(
    db: Session, document_id: uuid.UUID, comment_id: uuid.UUID
) -> DocumentComment:
    row = db.scalar(
        select(DocumentComment)
        .where(
            DocumentComment.id == comment_id,
            DocumentComment.document_id == document_id,
        )
        .options(selectinload(DocumentComment.author))
    )
    if row is None:
        raise AppError(404, "not_found", "Document not found.")
    return row
