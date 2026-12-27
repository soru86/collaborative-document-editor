"""Password hashing and session cookies.

Sessions live in Postgres. The cookie value is an unguessable id, not a
JWT, so logout is a real delete and a stolen cookie can expire server-side.
"""

import secrets
from datetime import timedelta

from fastapi import Request, Response
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.constants import DEMO_PASSWORD, SESSION_COOKIE
from app.errors import AppError
from app.models import Session as SessionRow
from app.models import User, utcnow
from app.settings import get_settings

# Argon2 via pwdlib. A module-level hasher keeps the parameters stable.
_HASHER = PasswordHash.recommended()
# Verified when the email is unknown so missing users and bad passwords
# take a similar amount of time.
_DUMMY_HASH = _HASHER.hash(DEMO_PASSWORD)


def hash_password(password: str) -> str:
    """Return an Argon2 hash for storage."""

    return _HASHER.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Return whether `password` matches a stored hash."""

    try:
        return bool(_HASHER.verify(password, password_hash))
    except Exception:
        return False


def authenticate(db: Session, email: str, password: str) -> User:
    """Return the user or raise 401. The message does not reveal which part failed."""

    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        verify_password(password, _DUMMY_HASH)
        raise _invalid()
    if not verify_password(password, user.password_hash):
        raise _invalid()
    return user


def start_session(db: Session, user: User, response: Response) -> None:
    """Persist a session and set the httpOnly cookie on `response`."""

    settings = get_settings()
    row = SessionRow(
        id=secrets.token_urlsafe(32),
        user_id=user.id,
        expires_at=utcnow() + timedelta(hours=settings.session_ttl_hours),
    )
    db.add(row)
    db.commit()
    response.set_cookie(
        key=SESSION_COOKIE,
        value=row.id,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=settings.session_ttl_hours * 3600,
        path="/",
    )


def clear_session(db: Session, request: Request, response: Response) -> None:
    """Delete the server session, if any, and expire the cookie."""

    session_id = request.cookies.get(SESSION_COOKIE)
    if session_id:
        row = db.get(SessionRow, session_id)
        if row is not None:
            db.delete(row)
            db.commit()
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        samesite="lax",
        secure=get_settings().cookie_secure,
    )


def user_from_request(db: Session, request: Request) -> User:
    """Return the user for this request's cookie, or raise 401.

    Missing, unknown, and expired cookies share one response.
    """

    session_id = request.cookies.get(SESSION_COOKIE)
    if not session_id:
        raise _signed_out()
    row = db.get(SessionRow, session_id)
    if row is None or row.expires_at <= utcnow():
        if row is not None:
            db.delete(row)
            db.commit()
        raise _signed_out()
    return row.user


def _invalid() -> AppError:
    return AppError(401, "invalid_credentials", "Email or password is incorrect.")


def _signed_out() -> AppError:
    return AppError(401, "unauthorized", "Sign in required.")
