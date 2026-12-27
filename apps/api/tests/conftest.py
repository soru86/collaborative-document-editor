"""Shared fixtures for the API suite.

The suite talks to `folio_test`, never the demo database. Each test starts
from the three seeded accounts and an empty document library.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

# Point settings at the test database before the app module builds an engine.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://folio:folio@localhost:54329/folio_test",
)
os.environ["UPLOAD_DIR"] = os.environ.get("TEST_UPLOAD_DIR", "/tmp/folio-test-uploads")
os.environ["COOKIE_SECURE"] = "0"

from app.db import get_engine, reset_engine, session_factory  # noqa: E402
from app.main import create_app, upgrade_schema  # noqa: E402
from app.models import Base  # noqa: E402
from app.seed import seed_users  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def prepare_database() -> Iterator[None]:
    """Create tables once, then drop the engine when the session ends."""

    reset_engine()
    engine = get_engine()
    Base.metadata.drop_all(engine)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS alembic_version"))
    upgrade_schema()
    upload_root = Path(os.environ["UPLOAD_DIR"])
    if upload_root.exists():
        for child in upload_root.rglob("*"):
            if child.is_file():
                child.unlink()
    upload_root.mkdir(parents=True, exist_ok=True)
    yield
    reset_engine()


@pytest.fixture(autouse=True)
def clean_library() -> Iterator[None]:
    """Wipe documents and sessions, then restore the seeded users."""

    db = session_factory()()
    try:
        db.execute(
            text(
                "TRUNCATE attachments, document_comments, document_versions, "
                "document_shares, documents, sessions, users CASCADE"
            )
        )
        db.commit()
        seed_users(db)
    finally:
        db.close()
    yield


@pytest.fixture
def client() -> Iterator[TestClient]:
    """A client whose cookie jar starts empty."""

    with TestClient(create_app()) as test_client:
        yield test_client
