"""Auth behaviors locked for login, logout, and the current user.

These tests describe the session contract the auth routes must satisfy:
a valid password sets an httpOnly cookie, a bad password is 401, and
`/api/auth/me` is 401 when signed out.
"""

from fastapi.testclient import TestClient

from app.constants import SESSION_COOKIE
from tests.helpers import AVA, PASSWORD, sign_in


def test_login_returns_the_public_user_and_sets_an_httponly_cookie(client: TestClient) -> None:
    response = client.post("/api/auth/login", json={"email": AVA, "password": PASSWORD})

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == AVA
    assert body["name"] == "Ava"
    assert "id" in body
    assert "password" not in body
    cookie = response.cookies.get(SESSION_COOKIE)
    assert cookie
    set_cookie = response.headers.get("set-cookie", "")
    assert "httponly" in set_cookie.lower()
    assert "samesite=lax" in set_cookie.lower()


def test_login_rejects_a_wrong_password_without_revealing_the_account(client: TestClient) -> None:
    response = client.post("/api/auth/login", json={"email": AVA, "password": "wrong-password"})

    assert response.status_code == 401
    assert response.json() == {
        "error": {"code": "invalid_credentials", "message": "Email or password is incorrect."}
    }


def test_login_rejects_an_unknown_email_with_the_same_error(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"email": "nobody@ajaia.test", "password": PASSWORD},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_me_returns_the_signed_in_user(client: TestClient) -> None:
    sign_in(client, AVA)

    response = client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == AVA


def test_me_is_unauthorized_when_signed_out(client: TestClient) -> None:
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_logout_clears_the_session(client: TestClient) -> None:
    sign_in(client, AVA)

    logout = client.post("/api/auth/logout")
    me = client.get("/api/auth/me")

    assert logout.status_code == 204
    assert me.status_code == 401


def test_login_normalizes_email_case(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"email": "AVA@AJAIA.TEST", "password": PASSWORD},
    )

    assert response.status_code == 200
    assert response.json()["email"] == AVA
