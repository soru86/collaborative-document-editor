"""Shared sign-in helper and demo account constants for the API tests."""

from fastapi.testclient import TestClient

from app.constants import DEMO_PASSWORD

AVA = "ava@ajaia.test"
BEN = "ben@ajaia.test"
CASEY = "casey@ajaia.test"
PASSWORD = DEMO_PASSWORD


def sign_in(client: TestClient, email: str) -> None:
    """Log in and leave the session cookie on `client`."""

    response = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
