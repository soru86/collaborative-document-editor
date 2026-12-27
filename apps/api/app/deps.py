"""Request dependencies shared by routers."""

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.security import user_from_request


def require_user(request: Request, db: Session = Depends(get_db)) -> User:
    """The signed-in user, or 401 with `unauthorized`."""

    return user_from_request(db, request)
