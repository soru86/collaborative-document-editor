"""Values shared by the running service, the seed, and the test suite.

Demo accounts use the reserved `.test` domain so they cannot collide with
real mailboxes. Pydantic's `EmailStr` rejects that domain, which is why
request models validate email with `normalize_email` instead.
"""

DEMO_PASSWORD = "FolioDemo123"
DEMO_USERS: tuple[tuple[str, str], ...] = (
    ("ava@ajaia.test", "Ava"),
    ("ben@ajaia.test", "Ben"),
    ("casey@ajaia.test", "Casey"),
)
SESSION_COOKIE = "folio_session"
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_CONTENT_CHARS = 500_000
MAX_TITLE_CHARS = 200
# Burst autosaves inside this window reuse the latest snapshot instead of
# inserting a row per keystroke pause.
VERSION_COALESCE_SECONDS = 30
MAX_COMMENT_CHARS = 2000
