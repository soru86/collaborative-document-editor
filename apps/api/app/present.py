"""Map ORM rows into response schemas while a session is open."""

from typing import Literal

from app.models import (
    Attachment,
    Document,
    DocumentComment,
    DocumentShare,
    DocumentVersion,
    User,
)
from app.schemas import (
    AttachmentPublic,
    CommentPublic,
    DocumentDetail,
    DocumentSummary,
    SharePublic,
    VersionPublic,
)

Relationship = Literal["owner", "shared"]


def share_public(share: DocumentShare) -> SharePublic:
    """One share row plus the invited person's name and email."""

    return SharePublic(user_id=share.user.id, email=share.user.email, name=share.user.name)


def attachments_public(document: Document) -> list[AttachmentPublic]:
    """Imported files, oldest first."""

    rows: list[Attachment] = sorted(document.attachments, key=lambda item: item.created_at)
    return [
        AttachmentPublic(id=row.id, filename=row.filename, byte_size=row.byte_size)
        for row in rows
    ]


def document_summary(document: Document, relationship: Relationship) -> DocumentSummary:
    """Library card. `relationship` is `owner` or `shared`."""

    return DocumentSummary(
        id=document.id,
        title=document.title,
        relationship=relationship,
        owner_name=document.owner.name,
        updated_at=document.updated_at,
    )


def document_detail(document: Document, relationship: Relationship, viewer: User) -> DocumentDetail:
    """Full document. Share list is included only for the owner."""

    summary = document_summary(document, relationship)
    shares: list[SharePublic] | None = None
    if document.owner_id == viewer.id:
        ordered = sorted(document.shares, key=lambda item: item.user.email)
        shares = [share_public(item) for item in ordered]
    return DocumentDetail(
        id=summary.id,
        title=summary.title,
        content_html=document.content_html,
        relationship=summary.relationship,
        owner_id=document.owner_id,
        owner_name=summary.owner_name,
        updated_at=summary.updated_at,
        shares=shares,
        attachments=attachments_public(document),
    )


def comment_public(row: DocumentComment) -> CommentPublic:
    """One comment plus the author's display name."""

    return CommentPublic(
        id=row.id,
        document_id=row.document_id,
        parent_id=row.parent_id,
        body=row.body,
        author_id=row.author_id,
        author_name=row.author.name,
        resolved_at=row.resolved_at,
        created_at=row.created_at,
    )


def version_public(row: DocumentVersion) -> VersionPublic:
    """One snapshot plus the name of the person who saved it."""

    return VersionPublic(
        id=row.id,
        title=row.title,
        content_html=row.content_html,
        created_by_name=row.author.name,
        created_at=row.created_at,
    )
