"""Document version history locked before the version routes existed.

Saving a title or body records a snapshot. Restore puts that snapshot
back. A stranger still receives 404. A shared user can list and restore.
"""

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import session_factory
from app.models import utcnow
from tests.helpers import AVA, BEN, CASEY, sign_in


def _age_latest_version(document_id: str) -> None:
    """Move the newest snapshot outside the coalescing window."""

    db = session_factory()()
    try:
        db.execute(
            text(
                "UPDATE document_versions SET created_at = :created_at "
                "WHERE id = ("
                "SELECT id FROM document_versions "
                "WHERE document_id = CAST(:document_id AS uuid) "
                "ORDER BY created_at DESC LIMIT 1)"
            ),
            {
                "created_at": utcnow() - timedelta(seconds=31),
                "document_id": document_id,
            },
        )
        db.commit()
    finally:
        db.close()


def test_saving_content_creates_a_listable_snapshot(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={"title": "Draft"}).json()["id"]

    patched = client.patch(
        f"/api/documents/{document_id}",
        json={"content_html": "<p>First save</p>"},
    )
    assert patched.status_code == 200

    listed = client.get(f"/api/documents/{document_id}/versions")
    assert listed.status_code == 200
    versions = listed.json()
    assert len(versions) >= 1
    latest = versions[0]
    assert latest["title"] == "Draft"
    assert "First save" in latest["content_html"]
    assert latest["created_by_name"] == "Ava"
    assert "id" in latest
    assert "created_at" in latest

    opened = client.get(f"/api/documents/{document_id}/versions/{latest['id']}")
    assert opened.status_code == 200
    assert "First save" in opened.json()["content_html"]


def test_restore_brings_back_title_and_html(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={"title": "Alpha"}).json()["id"]
    client.patch(
        f"/api/documents/{document_id}",
        json={"title": "Alpha", "content_html": "<p>Alpha body</p>"},
    )
    first = client.get(f"/api/documents/{document_id}/versions").json()[0]

    _age_latest_version(document_id)
    client.patch(
        f"/api/documents/{document_id}",
        json={"title": "Beta", "content_html": "<p>Beta body</p>"},
    )

    restored = client.post(
        f"/api/documents/{document_id}/versions/{first['id']}/restore"
    )
    assert restored.status_code == 200
    assert restored.json()["title"] == "Alpha"
    assert "Alpha body" in restored.json()["content_html"]

    reopened = client.get(f"/api/documents/{document_id}")
    assert reopened.json()["title"] == "Alpha"
    assert "Alpha body" in reopened.json()["content_html"]

    versions = client.get(f"/api/documents/{document_id}/versions").json()
    assert any("Beta body" in item["content_html"] for item in versions)


def test_stranger_cannot_list_or_restore_versions(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={"title": "Private"}).json()["id"]
    client.patch(
        f"/api/documents/{document_id}",
        json={"content_html": "<p>Secret</p>"},
    )
    version_id = client.get(f"/api/documents/{document_id}/versions").json()[0]["id"]

    client.post("/api/auth/logout")
    sign_in(client, CASEY)

    listed = client.get(f"/api/documents/{document_id}/versions")
    opened = client.get(f"/api/documents/{document_id}/versions/{version_id}")
    restored = client.post(f"/api/documents/{document_id}/versions/{version_id}/restore")

    assert listed.status_code == 404
    assert opened.status_code == 404
    assert restored.status_code == 404
    assert listed.json()["error"]["code"] == "not_found"


def test_shared_user_can_list_and_restore_versions(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={"title": "Shared"}).json()["id"]
    client.patch(
        f"/api/documents/{document_id}",
        json={"content_html": "<p>Owner draft</p>"},
    )
    first = client.get(f"/api/documents/{document_id}/versions").json()[0]
    client.post(f"/api/documents/{document_id}/shares", json={"email": BEN})

    _age_latest_version(document_id)
    client.post("/api/auth/logout")
    sign_in(client, BEN)
    client.patch(
        f"/api/documents/{document_id}",
        json={"content_html": "<p>Ben edit</p>"},
    )

    listed = client.get(f"/api/documents/{document_id}/versions")
    assert listed.status_code == 200
    assert len(listed.json()) >= 1

    restored = client.post(
        f"/api/documents/{document_id}/versions/{first['id']}/restore"
    )
    assert restored.status_code == 200
    assert "Owner draft" in restored.json()["content_html"]
