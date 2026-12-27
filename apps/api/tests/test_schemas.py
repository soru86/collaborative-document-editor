"""Schema behaviors: unknown fields fail, and responses match the models.

These tests lock `extra = forbid` on write payloads and the public
shapes the client parses with Zod.
"""

from fastapi.testclient import TestClient

from app.schemas import DocumentDetail, DocumentSummary, UserPublic
from tests.helpers import AVA, PASSWORD, sign_in


def test_login_rejects_unknown_fields(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"email": AVA, "password": PASSWORD, "role": "admin"},
    )

    assert response.status_code == 422


def test_create_rejects_unknown_fields(client: TestClient) -> None:
    sign_in(client, AVA)

    response = client.post("/api/documents", json={"title": "Ok", "owner_id": "nope"})

    assert response.status_code == 422


def test_patch_rejects_unknown_fields(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={}).json()["id"]

    response = client.patch(
        f"/api/documents/{document_id}",
        json={"title": "Ok", "archived": True},
    )

    assert response.status_code == 422


def test_share_rejects_unknown_fields(client: TestClient) -> None:
    sign_in(client, AVA)
    document_id = client.post("/api/documents", json={}).json()["id"]

    response = client.post(
        f"/api/documents/{document_id}/shares",
        json={"email": "ben@ajaia.test", "role": "viewer"},
    )

    assert response.status_code == 422


def test_response_bodies_match_the_pydantic_models(client: TestClient) -> None:
    login = client.post("/api/auth/login", json={"email": AVA, "password": PASSWORD})
    UserPublic.model_validate(login.json())

    created = client.post("/api/documents", json={"title": "Contract"})
    DocumentDetail.model_validate(created.json())

    listed = client.get("/api/documents")
    DocumentSummary.model_validate(listed.json()[0])

    opened = client.get(f"/api/documents/{created.json()['id']}")
    DocumentDetail.model_validate(opened.json())
