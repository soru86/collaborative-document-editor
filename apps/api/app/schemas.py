"""Pydantic contracts for every request and response.

These models are the OpenAPI document. Unknown JSON fields are rejected.
ORM rows are never returned directly; routers map them into these types.
"""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.constants import MAX_COMMENT_CHARS, MAX_CONTENT_CHARS, MAX_TITLE_CHARS
from app.emails import normalize_email


class APIModel(BaseModel):
    """Base model: extra fields fail validation instead of being ignored."""

    model_config = ConfigDict(extra="forbid")


class ErrorBody(APIModel):
    """Machine code plus a sentence the UI can show."""

    code: str = Field(description="Stable identifier, for example not_found.")
    message: str = Field(description="Human-readable explanation.")


class ErrorResponse(APIModel):
    """Envelope for AppError responses."""

    error: ErrorBody


class UserPublic(APIModel):
    """The signed-in person. Password hashes never appear here."""

    id: uuid.UUID
    email: str
    name: str


class LoginRequest(APIModel):
    """Email and password for a seeded or local account."""

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return normalize_email(value)


def _clean_title(value: str) -> str:
    """Strip a title and refuse one that is only whitespace."""

    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Enter a title.")
    if len(cleaned) > MAX_TITLE_CHARS:
        raise ValueError("Title must be 200 characters or fewer.")
    return cleaned


class DocumentCreate(APIModel):
    """Optional title for a new empty document."""

    title: str = Field(default="Untitled", min_length=1, max_length=MAX_TITLE_CHARS)

    @field_validator("title")
    @classmethod
    def _title(cls, value: str) -> str:
        return _clean_title(value)


class DocumentUpdate(APIModel):
    """Partial update. At least one of title or content is required."""

    title: str | None = Field(default=None, min_length=1, max_length=MAX_TITLE_CHARS)
    content_html: str | None = Field(default=None, max_length=MAX_CONTENT_CHARS)

    @field_validator("title")
    @classmethod
    def _title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_title(value)

    def ensure_change(self) -> None:
        """Refuse a patch that names no field.

        Called by the route because an all-default body is still valid
        Pydantic input. The product rule is stricter than the types.
        """

        if self.title is None and self.content_html is None:
            raise ValueError("Provide a title or content to update.")


class ShareCreate(APIModel):
    """Email of an existing user who should gain access."""

    email: str = Field(min_length=3, max_length=255)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return normalize_email(value)


class SharePublic(APIModel):
    """One person, other than the owner, who can edit the document."""

    user_id: uuid.UUID
    email: str
    name: str


class AttachmentPublic(APIModel):
    """Original imported file kept beside the editable HTML."""

    id: uuid.UUID
    filename: str
    byte_size: int


class DocumentSummary(APIModel):
    """Library card. Content stays off this payload so the list stays small."""

    id: uuid.UUID
    title: str
    relationship: Literal["owner", "shared"] = Field(
        description="owner for documents the caller owns; shared for the rest."
    )
    owner_name: str
    updated_at: datetime


class DocumentDetail(APIModel):
    """Full document. `shares` is null unless the caller is the owner."""

    id: uuid.UUID
    title: str
    content_html: str
    relationship: Literal["owner", "shared"]
    owner_id: uuid.UUID
    owner_name: str
    updated_at: datetime
    shares: list[SharePublic] | None = None
    attachments: list[AttachmentPublic]


class CommentCreate(APIModel):
    """A new comment, or a reply when `parent_id` is set."""

    body: str = Field(min_length=1, max_length=MAX_COMMENT_CHARS)
    parent_id: uuid.UUID | None = None

    @field_validator("body")
    @classmethod
    def _body(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Enter a comment.")
        return cleaned


class CommentUpdate(APIModel):
    """Resolve or reopen a thread."""

    resolved: bool


class CommentPublic(APIModel):
    """One comment as the editor panel shows it."""

    id: uuid.UUID
    document_id: uuid.UUID
    parent_id: uuid.UUID | None
    body: str
    author_id: uuid.UUID
    author_name: str
    resolved_at: datetime | None
    created_at: datetime


class VersionPublic(APIModel):
    """One saved snapshot. List and preview share this shape."""

    id: uuid.UUID
    title: str
    content_html: str
    created_by_name: str
    created_at: datetime


class HealthResponse(APIModel):
    """Liveness payload for Compose and the deployment probe."""

    status: Literal["ok"]
