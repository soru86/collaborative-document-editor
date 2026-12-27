"""Who may read or change a document.

Two outcomes are easy to mix up, and they are different on purpose:

* 404 `not_found` when the document is missing OR the caller has no
  share. The body is identical so a stranger cannot learn that an id exists.
* 403 `forbidden` only after we already know the caller can see the
  document, and the action is reserved for the owner (share or delete).
"""

import uuid
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.errors import AppError
from app.models import Document, DocumentShare, User

Relationship = Literal["owner", "shared"]


def load_for_read(db: Session, document_id: uuid.UUID, user: User) -> tuple[Document, Relationship]:
    """Return the document and the caller's relationship, or raise 404."""

    document = db.scalar(
        select(Document)
        .where(Document.id == document_id)
        .options(
            selectinload(Document.owner),
            selectinload(Document.shares).selectinload(DocumentShare.user),
            selectinload(Document.attachments),
        )
    )
    if document is None:
        raise _missing()
    if document.owner_id == user.id:
        return document, "owner"
    share = db.scalar(
        select(DocumentShare).where(
            DocumentShare.document_id == document.id,
            DocumentShare.user_id == user.id,
        )
    )
    if share is None:
        # Same error as a missing id. Do not switch this to 403.
        raise _missing()
    return document, "shared"


def load_for_owner(db: Session, document_id: uuid.UUID, user: User) -> Document:
    """Return the document when `user` owns it.

    A shared collaborator gets 403. Everyone else gets the 404 from
    `load_for_read`, including callers with no access.
    """

    document, relationship = load_for_read(db, document_id, user)
    if relationship != "owner":
        raise AppError(403, "forbidden", "Only the owner can do that.")
    return document


def _missing() -> AppError:
    return AppError(404, "not_found", "Document not found.")
