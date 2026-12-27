"""ASGI application.

`create_app` builds a new FastAPI instance so tests can construct one
after pointing settings at the test database. The module-level `app`
is what Uvicorn serves.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import FastAPI

from app.collab import CollabHub, set_hub
from app.db import session_factory
from app.errors import install_error_handlers
from app.routers import auth, collab, documents, health
from app.seed import seed_users


def upgrade_schema() -> None:
    """Apply Alembic revisions up to head for the current database URL."""

    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Migrate, then seed Ava, Ben, and Casey before the process serves traffic."""

    upgrade_schema()
    db = session_factory()()
    try:
        seed_users(db)
    finally:
        db.close()
    hub = CollabHub()
    await hub.start()
    set_hub(hub)
    try:
        yield
    finally:
        await hub.stop()
        set_hub(None)


def create_app() -> FastAPI:
    """Build the Folio API with routers and the error envelope."""

    app = FastAPI(
        title="Folio",
        version="1.0.0",
        summary="Shared document editor API.",
        description=(
            "Built test-first. The pytest suite in tests/ is the specification "
            "for auth, documents, sharing, and import. Schemas reject unknown fields."
        ),
        lifespan=lifespan,
    )
    install_error_handlers(app)
    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(documents.router, prefix="/api")
    app.include_router(collab.router, prefix="/api")
    return app


app = create_app()
