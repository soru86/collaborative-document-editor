"""Render provides postgresql:// URLs; the API must open them with psycopg."""

from app.settings import Settings


def test_render_database_url_uses_psycopg() -> None:
    settings = Settings(database_url="postgresql://folio:secret@db.example/folio")

    assert settings.database_url == "postgresql+psycopg://folio:secret@db.example/folio"


def test_postgres_scheme_uses_psycopg() -> None:
    settings = Settings(database_url="postgres://folio:secret@db.example/folio")

    assert settings.database_url == "postgresql+psycopg://folio:secret@db.example/folio"


def test_existing_psycopg_url_is_unchanged() -> None:
    url = "postgresql+psycopg://folio:folio@localhost:54329/folio"
    settings = Settings(database_url=url)

    assert settings.database_url == url
