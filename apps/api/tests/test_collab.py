"""Live collaboration access locked before the WebSocket route existed.

A signed-in owner can open the document room. A signed-out caller and a
stranger are refused. HTML save and reload still work beside the room.
"""

from fastapi.testclient import TestClient
from pycrdt import Doc, XmlFragment
from sqlalchemy import text
from starlette.websockets import WebSocketDisconnect

from app.db import session_factory
from tests.helpers import AVA, BEN, CASEY, sign_in
from tests.test_versions import _age_latest_version


def _document(client: TestClient) -> str:
    sign_in(client, AVA)
    return str(client.post("/api/documents", json={"title": "Live"}).json()["id"])


def test_unsigned_websocket_is_rejected(client: TestClient) -> None:
    document_id = _document(client)
    client.post("/api/auth/logout")

    try:
        with client.websocket_connect(f"/api/documents/{document_id}/collab"):
            raise AssertionError("unsigned collab socket should not stay open")
    except WebSocketDisconnect:
        pass


def test_stranger_websocket_is_rejected(client: TestClient) -> None:
    document_id = _document(client)
    client.post("/api/auth/logout")
    sign_in(client, CASEY)

    try:
        with client.websocket_connect(f"/api/documents/{document_id}/collab"):
            raise AssertionError("stranger collab socket should not stay open")
    except WebSocketDisconnect:
        pass


def test_owner_can_open_the_collab_room(client: TestClient) -> None:
    document_id = _document(client)

    with client.websocket_connect(f"/api/documents/{document_id}/collab") as socket:
        message = socket.receive_bytes()
        assert isinstance(message, bytes)
        assert len(message) > 0


def test_shared_user_can_open_the_collab_room(client: TestClient) -> None:
    document_id = _document(client)
    client.post(f"/api/documents/{document_id}/shares", json={"email": BEN})
    client.post("/api/auth/logout")
    sign_in(client, BEN)

    with client.websocket_connect(f"/api/documents/{document_id}/collab") as socket:
        message = socket.receive_bytes()
        assert len(message) > 0


def test_html_snapshot_still_saves_beside_collab(client: TestClient) -> None:
    document_id = _document(client)

    with client.websocket_connect(f"/api/documents/{document_id}/collab"):
        patched = client.patch(
            f"/api/documents/{document_id}",
            json={"content_html": "<p>Still saved</p>"},
        )
        assert patched.status_code == 200

    reopened = client.get(f"/api/documents/{document_id}")
    assert "Still saved" in reopened.json()["content_html"]


def test_restore_closes_the_live_room_and_keeps_snapshot_html(client: TestClient) -> None:
    document_id = _document(client)
    client.patch(f"/api/documents/{document_id}", json={"content_html": "<p>First draft</p>"})
    versions = client.get(f"/api/documents/{document_id}/versions").json()
    first_id = next(item["id"] for item in versions if "First draft" in item["content_html"])
    _age_latest_version(document_id)
    client.patch(f"/api/documents/{document_id}", json={"content_html": "<p>Second draft</p>"})

    with client.websocket_connect(f"/api/documents/{document_id}/collab") as socket:
        socket.receive_bytes()
        restored = client.post(f"/api/documents/{document_id}/versions/{first_id}/restore")
        assert restored.status_code == 200
        assert "First draft" in restored.json()["content_html"]
        try:
            socket.receive_bytes()
            raise AssertionError("restore should close the live collab socket")
        except WebSocketDisconnect as closed:
            assert closed.code == 4400

    reopened = client.get(f"/api/documents/{document_id}")
    assert "First draft" in reopened.json()["content_html"]
    assert "Second draft" not in reopened.json()["content_html"]


def test_empty_collab_room_is_seeded_from_html(client: TestClient) -> None:
    document_id = _document(client)
    client.patch(
        f"/api/documents/{document_id}",
        json={"content_html": "<p>Seed from <strong>HTML</strong></p>"},
    )

    with client.websocket_connect(f"/api/documents/{document_id}/collab") as socket:
        socket.receive_bytes()

    db = session_factory()()
    try:
        stored = db.execute(
            text("SELECT ydoc_state FROM documents WHERE id = CAST(:id AS uuid)"),
            {"id": document_id},
        ).scalar()
    finally:
        db.close()

    assert stored is not None
    ydoc: Doc[XmlFragment] = Doc()
    ydoc.apply_update(stored)
    fragment = ydoc.get("default", type=XmlFragment)
    rendered = str(fragment)
    assert "Seed from" in rendered
    assert "HTML" in rendered


def test_collab_room_persists_ydoc_state(client: TestClient) -> None:
    document_id = _document(client)

    with client.websocket_connect(f"/api/documents/{document_id}/collab") as socket:
        socket.receive_bytes()

    db = session_factory()()
    try:
        stored = db.execute(
            text("SELECT ydoc_state FROM documents WHERE id = CAST(:id AS uuid)"),
            {"id": document_id},
        ).scalar()
    finally:
        db.close()

    assert stored is not None
    assert len(stored) > 0
