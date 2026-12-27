"""Create the three demo accounts. Safe to run on every boot."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.constants import DEMO_PASSWORD, DEMO_USERS
from app.models import User
from app.security import hash_password


def seed_users(db: Session) -> None:
    """Insert any demo user that is not already present.

    Passwords are replaced only when the account is first created.
    Restarting the API does not reset a password a reviewer already has.
    """

    password_hash = hash_password(DEMO_PASSWORD)
    for email, name in DEMO_USERS:
        existing = db.scalar(select(User).where(User.email == email))
        if existing is None:
            db.add(User(email=email, name=name, password_hash=password_hash))
    db.commit()
