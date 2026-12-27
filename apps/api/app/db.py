"""SQLAlchemy engine and session factory.

The engine is created on first use from the current settings. Tests call
`reset_engine` after pointing `DATABASE_URL` at `folio_test`, so the
suite never opens the demo database.
"""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.settings import get_settings

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    """Return the process-wide engine, creating it if needed."""

    global _engine, _session_factory
    if _engine is None:
        _engine = create_engine(get_settings().database_url, pool_pre_ping=True)
        _session_factory = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def session_factory() -> sessionmaker[Session]:
    """Return the session factory bound to `get_engine()`."""

    get_engine()
    if _session_factory is None:
        raise RuntimeError("Session factory was not created with the engine.")
    return _session_factory


def get_db() -> Iterator[Session]:
    """FastAPI dependency that yields one session per request."""

    db = session_factory()()
    try:
        yield db
    finally:
        db.close()


def reset_engine() -> None:
    """Drop the cached engine. Tests call this after changing settings."""

    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
