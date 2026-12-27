"""Document create, rename, save, reopen, and missing-id behaviors.

These tests lock persistence of sanitized HTML and the rule that a
signed-out caller cannot list or open documents.
"""

import uuid

from fastapi.testclient import TestClient

from tests.helpers import AVA, sign_in


def test_create_list_and_reopen_a_document(client: TestClient) -> None:
    sign_in(client, AVA)

    created = client.post("/api/documents", json={"title": "Sprint notes"})
    assert created.status_code == 201
    document_id = created.json()["id"]
    assert created.json()["title"] == "Sprint notes"
    assert created.json()["relationship"] == "owner"
    assert created.json()["content_html"] == "<p></p>"

    listed = client.get("/api/documents")
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == document_id
    assert listed.json()[0]["relationship"] == "owner"
    assert "content_html" not in listed.json()[0]

    opened = client.get(f"/api/documents/{document_id}")
    assert opened.status_code == 200
    assert opened.json()["title"] == "Sprint notes"


def test_rename_and_save_content_survive_a_fresh_get(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={}).json()["id"]

    patched = client.patch(
        f"/api/documents/{document_id}",
        json={
            "title": "Renamed",
            "content_html": "<h1>Hello</h1><p><strong>Bold</strong> and <em>italic</em></p>",
        },
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Renamed"

    reopened = client.get(f"/api/documents/{document_id}")
    assert reopened.json()["title"] == "Renamed"
    assert "<h1>Hello</h1>" in reopened.json()["content_html"]
    assert "<strong>Bold</strong>" in reopened.json()["content_html"]


def test_save_strips_script_tags_before_storage(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={}).json()["id"]

    patched = client.patch(
        f"/api/documents/{document_id}",
        json={"content_html": "<p>Safe</p><script>alert(1)</script>"},
    )

    assert patched.status_code == 200
    assert "<script>" not in patched.json()["content_html"]
    assert "Safe" in patched.json()["content_html"]


def test_missing_document_is_not_found(client: TestClient) -> None:
    sign_in(client, AVA)

    response = client.get(f"/api/documents/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Document not found."}
    }


def test_signed_out_caller_cannot_list_documents(client: TestClient) -> None:
    response = client.get("/api/documents")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_whitespace_title_is_rejected(client: TestClient) -> None:
    sign_in(client, AVA)

    created = client.post("/api/documents", json={"title": "   "})

    assert created.status_code == 422


def test_empty_patch_is_rejected(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={}).json()["id"]

    response = client.patch(f"/api/documents/{document_id}", json={})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "empty_update"


def test_owner_can_delete_a_document(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={"title": "Temp"}).json()["id"]

    deleted = client.delete(f"/api/documents/{document_id}")
    missing = client.get(f"/api/documents/{document_id}")

    assert deleted.status_code == 204
    assert missing.status_code == 404
