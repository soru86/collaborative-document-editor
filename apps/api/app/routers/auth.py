"""Sign-in, sign-out, and the current user.

Unauthenticated calls receive 401 `unauthorized`. A wrong password
receives 401 `invalid_credentials` without saying whether the email exists.
"""

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_user
from app.models import User
from app.schemas import LoginRequest, UserPublic
from app.security import authenticate, clear_session, start_session

router = APIRouter(prefix="/auth", tags=["auth"])


def _public(user: User) -> UserPublic:
    return UserPublic(id=user.id, email=user.email, name=user.name)


@router.post("/login", response_model=UserPublic)
def login(body: LoginRequest, response: Response, db: Session = Depends(get_db)) -> UserPublic:
    """Check the password, start a session, and set the cookie."""

    user = authenticate(db, body.email, body.password)
    start_session(db, user, response)
    return _public(user)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    """Delete the current session. Safe to call when already signed out."""

    clear_session(db, request, response)


@router.get("/me", response_model=UserPublic)
def me(user: User = Depends(require_user)) -> UserPublic:
    """Return the user attached to the session cookie."""

    return _public(user)
