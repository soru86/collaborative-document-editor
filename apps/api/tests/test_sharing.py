"""Sharing and access behaviors locked before the share routes.

The owner can grant access. A shared user can read and edit. A stranger
receives the same 404 as a missing id. Only the owner can share or delete.
"""

from fastapi.testclient import TestClient

from tests.helpers import AVA, BEN, CASEY, sign_in


def _owned_document(client: TestClient) -> str:
    sign_in(client, AVA)
    created = client.post("/api/documents", json={"title": "Shared draft"})
    assert created.status_code == 201
    return str(created.json()["id"])


def test_owner_grants_access_and_shared_user_can_edit(client: TestClient) -> None:
    document_id = _owned_document(client)

    granted = client.post(f"/api/documents/{document_id}/shares", json={"email": BEN})
    assert granted.status_code == 201
    assert granted.json()["email"] == BEN

    client.post("/api/auth/logout")
    sign_in(client, BEN)

    opened = client.get(f"/api/documents/{document_id}")
    assert opened.status_code == 200
    assert opened.json()["relationship"] == "shared"
    assert opened.json()["shares"] is None

    edited = client.patch(
        f"/api/documents/{document_id}",
        json={"content_html": "<p>Ben was here</p>"},
    )
    assert edited.status_code == 200
    assert "Ben was here" in edited.json()["content_html"]

    listed = client.get("/api/documents")
    assert listed.json()[0]["relationship"] == "shared"
    assert listed.json()[0]["id"] == document_id


def test_stranger_receives_not_found(client: TestClient) -> None:
    document_id = _owned_document(client)
    client.post("/api/auth/logout")
    sign_in(client, CASEY)

    opened = client.get(f"/api/documents/{document_id}")
    patched = client.patch(f"/api/documents/{document_id}", json={"title": "Nope"})

    assert opened.status_code == 404
    assert opened.json()["error"]["code"] == "not_found"
    assert patched.status_code == 404


def test_shared_user_cannot_share_or_delete(client: TestClient) -> None:
    document_id = _owned_document(client)
    client.post(f"/api/documents/{document_id}/shares", json={"email": BEN})
    client.post("/api/auth/logout")
    sign_in(client, BEN)

    share = client.post(f"/api/documents/{document_id}/shares", json={"email": CASEY})
    delete = client.delete(f"/api/documents/{document_id}")

    assert share.status_code == 403
    assert share.json()["error"]["code"] == "forbidden"
    assert delete.status_code == 403


def test_share_rejects_self_unknown_and_duplicate(client: TestClient) -> None:
    document_id = _owned_document(client)

    self_share = client.post(f"/api/documents/{document_id}/shares", json={"email": AVA})
    unknown = client.post(
        f"/api/documents/{document_id}/shares",
        json={"email": "nobody@ajaia.test"},
    )
    first = client.post(f"/api/documents/{document_id}/shares", json={"email": BEN})
    duplicate = client.post(f"/api/documents/{document_id}/shares", json={"email": BEN})

    assert self_share.status_code == 422
    assert self_share.json()["error"]["code"] == "cannot_share_self"
    assert unknown.status_code == 422
    assert unknown.json()["error"]["code"] == "user_not_found"
    assert first.status_code == 201
    assert duplicate.status_code == 422
    assert duplicate.json()["error"]["code"] == "already_shared"


def test_owner_sees_the_share_list_and_can_revoke(client: TestClient) -> None:
    document_id = _owned_document(client)
    granted = client.post(f"/api/documents/{document_id}/shares", json={"email": BEN})
    user_id = granted.json()["user_id"]

    detail = client.get(f"/api/documents/{document_id}")
    assert detail.json()["shares"][0]["email"] == BEN

    revoked = client.delete(f"/api/documents/{document_id}/shares/{user_id}")
    assert revoked.status_code == 204

    client.post("/api/auth/logout")
    sign_in(client, BEN)
    blocked = client.get(f"/api/documents/{document_id}")
    assert blocked.status_code == 404


def test_library_separates_owned_and_shared_documents(client: TestClient) -> None:
    document_id = _owned_document(client)
    client.post(f"/api/documents/{document_id}/shares", json={"email": BEN})
    client.post("/api/auth/logout")
    sign_in(client, BEN)
    client.post("/api/documents", json={"title": "Ben's own"})

    listed = client.get("/api/documents")
    relationships = {item["title"]: item["relationship"] for item in listed.json()}

    assert relationships["Ben's own"] == "owner"
    assert relationships["Shared draft"] == "shared"
