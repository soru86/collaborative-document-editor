"""Document, sharing, and import routes.

Every route requires a session. A caller with no access gets 404, the
same as a missing id. A collaborator who tries to share or delete gets
403, because they can already see the document.
"""

import uuid
from collections.abc import Sequence

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.access import Relationship, load_for_read
from app.collab import get_hub
from app.constants import MAX_UPLOAD_BYTES
from app.db import get_db
from app.deps import require_user
from app.errors import AppError
from app.models import User
from app.present import (
    comment_public,
    document_detail,
    document_summary,
    share_public,
    version_public,
)
from app.schemas import (
    CommentCreate,
    CommentPublic,
    CommentUpdate,
    DocumentCreate,
    DocumentDetail,
    DocumentSummary,
    DocumentUpdate,
    ShareCreate,
    SharePublic,
    VersionPublic,
)
from app.services import comments as comment_service
from app.services import documents as service
from app.services import versions as version_service

router = APIRouter(prefix="/documents", tags=["documents"])


def _relationship(value: str) -> Relationship:
    if value == "owner":
        return "owner"
    if value == "shared":
        return "shared"
    raise AppError(500, "server_error", "Could not load that document.")


@router.get("", response_model=list[DocumentSummary])
def list_documents(
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> Sequence[DocumentSummary]:
    """Documents the caller owns, then documents shared with them, newest first."""

    rows = service.list_documents(db, user)
    return [document_summary(document, _relationship(kind)) for document, kind in rows]


@router.post("", response_model=DocumentDetail, status_code=201)
def create_document(
    body: DocumentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> DocumentDetail:
    """Create an empty document owned by the caller."""

    document = service.create_document(db, user, body.title)
    return document_detail(document, "owner", user)


@router.post("/import", response_model=DocumentDetail, status_code=201)
def import_document(
    file: UploadFile = File(description="A .txt, .md, or .docx file up to 2 MB."),
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> DocumentDetail:
    """Import a file into a new editable document and keep the original."""

    payload = file.file.read(MAX_UPLOAD_BYTES + 1)
    filename = file.filename or ""
    document = service.import_document(db, user, filename, payload)
    return document_detail(document, "owner", user)


@router.get("/{document_id}", response_model=DocumentDetail)
def get_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> DocumentDetail:
    """Open one document the caller owns or has been given access to."""

    document, relationship = load_for_read(db, document_id, user)
    return document_detail(document, relationship, user)


@router.patch("/{document_id}", response_model=DocumentDetail)
def update_document(
    document_id: uuid.UUID,
    body: DocumentUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> DocumentDetail:
    """Rename the document, replace its HTML, or both."""

    try:
        body.ensure_change()
    except ValueError as exc:
        raise AppError(422, "empty_update", str(exc)) from exc
    document = service.update_document(db, user, document_id, body.title, body.content_html)
    detail_relationship: Relationship = "owner" if document.owner_id == user.id else "shared"
    return document_detail(document, detail_relationship, user)


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> None:
    """Delete a document. Shared users are refused with 403."""

    service.delete_document(db, user, document_id)


@router.post("/{document_id}/shares", response_model=SharePublic, status_code=201)
def grant_share(
    document_id: uuid.UUID,
    body: ShareCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> SharePublic:
    """Grant an existing user access by email. Owner only."""

    share = service.grant_share(db, user, document_id, body.email)
    return share_public(share)


@router.delete("/{document_id}/shares/{user_id}", status_code=204)
def revoke_share(
    document_id: uuid.UUID,
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> None:
    """Remove access. Owner only."""

    service.revoke_share(db, user, document_id, user_id)


@router.get("/{document_id}/comments", response_model=list[CommentPublic])
def list_comments(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> list[CommentPublic]:
    """Comment thread, oldest first. Owner or shared user."""

    rows = comment_service.list_comments(db, user, document_id)
    return [comment_public(row) for row in rows]


@router.post("/{document_id}/comments", response_model=CommentPublic, status_code=201)
def create_comment(
    document_id: uuid.UUID,
    body: CommentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> CommentPublic:
    """Add a comment or a reply. Owner or shared user."""

    row = comment_service.create_comment(db, user, document_id, body.body, body.parent_id)
    return comment_public(row)


@router.patch("/{document_id}/comments/{comment_id}", response_model=CommentPublic)
def update_comment(
    document_id: uuid.UUID,
    comment_id: uuid.UUID,
    body: CommentUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> CommentPublic:
    """Resolve or reopen a comment. Owner or shared user."""

    row = comment_service.set_resolved(db, user, document_id, comment_id, body.resolved)
    return comment_public(row)


@router.delete("/{document_id}/comments/{comment_id}", status_code=204)
def delete_comment(
    document_id: uuid.UUID,
    comment_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> None:
    """Delete a comment. Author or owner."""

    comment_service.delete_comment(db, user, document_id, comment_id)


@router.get("/{document_id}/versions", response_model=list[VersionPublic])
def list_versions(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> list[VersionPublic]:
    """Saved snapshots, newest first. Owner or shared user."""

    rows = version_service.list_versions(db, user, document_id)
    return [version_public(row) for row in rows]


@router.get("/{document_id}/versions/{version_id}", response_model=VersionPublic)
def get_version(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> VersionPublic:
    """One snapshot for preview. Owner or shared user."""

    return version_public(version_service.get_version(db, user, document_id, version_id))


@router.post("/{document_id}/versions/{version_id}/restore", response_model=DocumentDetail)
async def restore_version(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> DocumentDetail:
    """Put a snapshot back as the live document. Owner or shared user."""

    document = version_service.restore_version(db, user, document_id, version_id)
    await get_hub().reset_document(document.id)
    loaded, loaded_relationship = load_for_read(db, document.id, user)
    return document_detail(loaded, loaded_relationship, user)
