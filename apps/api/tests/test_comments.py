"""Comment thread behaviors locked before the comment routes existed.

Owner and shared users can comment, reply, resolve, and reopen. Empty
bodies are rejected. A stranger receives 404. The author or the owner
can delete a comment.
"""

from fastapi.testclient import TestClient

from tests.helpers import AVA, BEN, CASEY, sign_in


def _shared_document(client: TestClient) -> str:
    sign_in(client, AVA)
    document_id = str(client.post("/api/documents", json={"title": "Notes"}).json()["id"])
    granted = client.post(f"/api/documents/{document_id}/shares", json={"email": BEN})
    assert granted.status_code == 201
    return document_id


def test_owner_can_comment_reply_resolve_and_reopen(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={"title": "Notes"}).json()["id"]

    created = client.post(
        f"/api/documents/{document_id}/comments",
        json={"body": "Please tighten the intro."},
    )
    assert created.status_code == 201
    comment_id = created.json()["id"]
    assert created.json()["body"] == "Please tighten the intro."
    assert created.json()["author_name"] == "Ava"
    assert created.json()["resolved_at"] is None
    assert created.json()["parent_id"] is None

    reply = client.post(
        f"/api/documents/{document_id}/comments",
        json={"body": "Done.", "parent_id": comment_id},
    )
    assert reply.status_code == 201
    assert reply.json()["parent_id"] == comment_id

    resolved = client.patch(
        f"/api/documents/{document_id}/comments/{comment_id}",
        json={"resolved": True},
    )
    assert resolved.status_code == 200
    assert resolved.json()["resolved_at"] is not None

    reopened = client.patch(
        f"/api/documents/{document_id}/comments/{comment_id}",
        json={"resolved": False},
    )
    assert reopened.status_code == 200
    assert reopened.json()["resolved_at"] is None

    listed = client.get(f"/api/documents/{document_id}/comments")
    assert listed.status_code == 200
    bodies = [item["body"] for item in listed.json()]
    assert "Please tighten the intro." in bodies
    assert "Done." in bodies


def test_empty_comment_is_rejected(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={}).json()["id"]

    response = client.post(
        f"/api/documents/{document_id}/comments",
        json={"body": "   "},
    )

    assert response.status_code == 422


def test_shared_user_can_comment(client: TestClient) -> None:
    document_id = _shared_document(client)
    client.post("/api/auth/logout")
    sign_in(client, BEN)

    created = client.post(
        f"/api/documents/{document_id}/comments",
        json={"body": "Ben was here."},
    )
    listed = client.get(f"/api/documents/{document_id}/comments")

    assert created.status_code == 201
    assert created.json()["author_name"] == "Ben"
    assert listed.status_code == 200
    assert listed.json()[0]["body"] == "Ben was here."


def test_stranger_cannot_read_or_write_comments(client: TestClient) -> None:
    document_id = _shared_document(client)
    created = client.post(
        f"/api/documents/{document_id}/comments",
        json={"body": "Owner note"},
    )
    comment_id = created.json()["id"]

    client.post("/api/auth/logout")
    sign_in(client, CASEY)

    listed = client.get(f"/api/documents/{document_id}/comments")
    posted = client.post(
        f"/api/documents/{document_id}/comments",
        json={"body": "Nope"},
    )
    patched = client.patch(
        f"/api/documents/{document_id}/comments/{comment_id}",
        json={"resolved": True},
    )
    deleted = client.delete(f"/api/documents/{document_id}/comments/{comment_id}")

    assert listed.status_code == 404
    assert posted.status_code == 404
    assert patched.status_code == 404
    assert deleted.status_code == 404


def test_author_or_owner_can_delete_a_comment(client: TestClient) -> None:
    document_id = _shared_document(client)
    client.post("/api/auth/logout")
    sign_in(client, BEN)
    bens = client.post(
        f"/api/documents/{document_id}/comments",
        json={"body": "Ben comment"},
    ).json()["id"]

    deleted = client.delete(f"/api/documents/{document_id}/comments/{bens}")
    assert deleted.status_code == 204

    client.post("/api/auth/logout")
    sign_in(client, AVA)
    owners = client.post(
        f"/api/documents/{document_id}/comments",
        json={"body": "Ava comment"},
    ).json()["id"]
    client.post("/api/auth/logout")
    sign_in(client, BEN)
    forbidden = client.delete(f"/api/documents/{document_id}/comments/{owners}")
    assert forbidden.status_code == 403

    client.post("/api/auth/logout")
    sign_in(client, AVA)
    owner_delete = client.delete(f"/api/documents/{document_id}/comments/{owners}")
    assert owner_delete.status_code == 204
