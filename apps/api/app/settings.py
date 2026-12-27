"""Process configuration.

Environment variables override the defaults. Tests set `DATABASE_URL`
and `UPLOAD_DIR` before creating an engine, so nothing here is cached.
"""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for one API process."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://folio:folio@localhost:54329/folio"
    upload_dir: Path = Path("./uploads")
    # Local HTTP must leave this off. Set COOKIE_SECURE=1 only behind HTTPS.
    cookie_secure: bool = False
    session_ttl_hours: int = 24 * 14

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        """Accept Render's postgresql:// URLs with the installed psycopg driver."""

        if value.startswith("postgres://"):
            value = "postgresql://" + value.removeprefix("postgres://")
        if value.startswith("postgresql://"):
            return "postgresql+psycopg://" + value.removeprefix("postgresql://")
        return value


def get_settings() -> Settings:
    """Read settings from the current environment.

    A new object is built on every call so a test can change the
    environment without restarting the interpreter.
    """

    return Settings()
