import uuid

from tests.conftest import register_user

REGISTER_PAYLOAD = {
    "name": "Test User",
    "email": "user@example.com",
    "password": "Password123!",
}


def _login(client, email: str = "user@example.com", password: str = "Password123!"):
    return client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )


def _refresh(client, raw_token: str):
    client.cookies.clear()
    client.cookies.set("refresh_token", raw_token, path="/api/v1/auth")
    return client.post("/api/v1/auth/refresh")


def test_register_returns_user_without_secrets(client) -> None:
    response = register_user(client, email="User@Example.com")

    assert response.status_code == 201
    body = response.json()
    uuid.UUID(body["id"])
    assert body["name"] == "Test User"
    assert body["email"] == "user@example.com"
    assert "password" not in body
    assert "password_hash" not in body


def test_duplicate_email_is_rejected_case_insensitively(client) -> None:
    assert register_user(client, email="User@Example.com").status_code == 201

    response = register_user(client, email="user@example.COM")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"


def test_login_sets_httponly_cookie_and_me_works(client) -> None:
    assert register_user(client).status_code == 201

    response = _login(client)

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900
    assert body["user"]["email"] == "user@example.com"

    set_cookie = response.headers["set-cookie"]
    assert "refresh_token=" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "Path=/api/v1/auth" in set_cookie
    assert "SameSite=lax" in set_cookie

    me = client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["id"] == body["user"]["id"]


def test_login_with_invalid_credentials_is_rejected(client) -> None:
    assert register_user(client).status_code == 201

    wrong_password = _login(client, password="WrongPassword123!")
    unknown_email = _login(client, email="nobody@example.com")

    assert wrong_password.status_code == 401
    assert wrong_password.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert unknown_email.status_code == 401
    assert unknown_email.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_is_rate_limited_after_five_attempts(client) -> None:
    assert register_user(client).status_code == 201

    for _ in range(5):
        assert _login(client, password="WrongPassword123!").status_code == 401

    blocked = _login(client, password="WrongPassword123!")

    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"


def test_refresh_rotates_and_detects_reuse(client) -> None:
    assert register_user(client).status_code == 201
    login = _login(client)
    first_token = login.cookies.get("refresh_token")
    assert first_token

    first_refresh = _refresh(client, first_token)
    assert first_refresh.status_code == 200
    second_token = first_refresh.cookies.get("refresh_token")
    assert second_token
    assert second_token != first_token

    reuse = _refresh(client, first_token)
    assert reuse.status_code == 401
    assert reuse.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"

    # Reuse detection revokes the whole family, including the newest token.
    after_reuse = _refresh(client, second_token)
    assert after_reuse.status_code == 401


def test_logout_revokes_refresh_token(client) -> None:
    assert register_user(client).status_code == 201
    raw_token = _login(client).cookies.get("refresh_token")
    assert raw_token

    client.cookies.clear()
    client.cookies.set("refresh_token", raw_token, path="/api/v1/auth")
    logout = client.post("/api/v1/auth/logout")

    assert logout.status_code == 204
    assert _refresh(client, raw_token).status_code == 401


def test_refresh_is_rate_limited_after_ten_rotations(client) -> None:
    assert register_user(client).status_code == 201
    raw_token = _login(client).cookies.get("refresh_token")
    assert raw_token

    for _ in range(10):
        response = _refresh(client, raw_token)
        assert response.status_code == 200
        raw_token = response.cookies.get("refresh_token")
        assert raw_token

    blocked = _refresh(client, raw_token)

    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"


def test_me_requires_a_valid_access_token(client) -> None:
    missing = client.get("/api/v1/me")
    invalid = client.get(
        "/api/v1/me",
        headers={"Authorization": "Bearer not-a-real-token"},
    )

    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "UNAUTHORIZED"
    assert invalid.status_code == 401
    assert invalid.json()["error"]["code"] == "INVALID_ACCESS_TOKEN"


def test_public_signup_can_be_disabled(client, monkeypatch) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "ALLOW_PUBLIC_SIGNUP", False)

    response = client.post("/api/v1/auth/register", json=REGISTER_PAYLOAD)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "SIGNUP_DISABLED"
