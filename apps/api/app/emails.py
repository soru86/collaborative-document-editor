"""Email normalization that allows the reserved `.test` demo domain.

`EmailStr` depends on email-validator, which rejects `.test` as a
special-use domain. The seeded accounts are `*@ajaia.test` on purpose,
so they can be printed in a README without pointing at real inboxes.
"""

import re

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(value: str) -> str:
    """Return a lowercase email or raise `ValueError` for the request schema."""

    email = value.strip().lower()
    if not _EMAIL.fullmatch(email):
        raise ValueError("Enter a valid email address.")
    return email
