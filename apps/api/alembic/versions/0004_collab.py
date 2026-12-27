"""Persisted Yjs document state.

Revision ID: 0004_collab
Revises: 0003_comments
Create Date: 2026-12-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_collab"
down_revision: str | Sequence[str] | None = "0003_comments"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("documents", sa.Column("ydoc_state", sa.LargeBinary(), nullable=True))


def downgrade() -> None:
    op.drop_column("documents", "ydoc_state")
