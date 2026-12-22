"""Auth service: sign-up, sign-in, token refresh endpoints."""

from uuid import uuid4

import pytest
from jose import jwt

from models.orm import Department, Role


SIGNUP_PAYLOAD = {
    "first_name": "Alice",
    "last_name": "Wonder",
    "email": "alice@example.com",
    "username": "alice_wonder",
    "password": "SecurePass1",
    "department": "sales",
    "role": "employee",
}


# ---------------------------------------------------------------------------
# POST /auth/sign-up
# ---------------------------------------------------------------------------

def test_signup_creates_user_and_returns_token(client):
    r = client.post("/api/v1/auth/sign-up", json=SIGNUP_PAYLOAD)
    assert r.status_code == 201
    body = r.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert body["user"]["username"] == "alice_wonder"
    assert body["user"]["department"] == "sales"


def test_signup_token_contains_correct_claims(client):
    from config import get_settings
    r = client.post("/api/v1/auth/sign-up", json=SIGNUP_PAYLOAD)
    assert r.status_code == 201
    token = r.json()["access_token"]
    settings = get_settings()
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    assert payload["department"] == "sales"
    assert payload["role"] == "employee"
    assert "sub" in payload
    assert "exp" in payload


def test_signup_does_not_expose_password_hash(client):
    r = client.post("/api/v1/auth/sign-up", json=SIGNUP_PAYLOAD)
    assert r.status_code == 201
    assert "password_hash" not in r.json()
    assert "password_hash" not in r.json()["user"]


def test_signup_duplicate_email_rejected(client):
    client.post("/api/v1/auth/sign-up", json=SIGNUP_PAYLOAD)
    duplicate = {**SIGNUP_PAYLOAD, "username": "alice2"}
    r = client.post("/api/v1/auth/sign-up", json=duplicate)
    assert r.status_code == 409


def test_signup_duplicate_username_rejected(client):
    client.post("/api/v1/auth/sign-up", json=SIGNUP_PAYLOAD)
    duplicate = {**SIGNUP_PAYLOAD, "email": "other@example.com"}
    r = client.post("/api/v1/auth/sign-up", json=duplicate)
    assert r.status_code == 409


def test_signup_short_password_rejected(client):
    bad = {**SIGNUP_PAYLOAD, "password": "short"}
    r = client.post("/api/v1/auth/sign-up", json=bad)
    assert r.status_code == 422


def test_signup_invalid_email_rejected(client):
    bad = {**SIGNUP_PAYLOAD, "email": "not-an-email"}
    r = client.post("/api/v1/auth/sign-up", json=bad)
    assert r.status_code == 422


def test_signup_short_username_rejected(client):
    bad = {**SIGNUP_PAYLOAD, "username": "ab"}
    r = client.post("/api/v1/auth/sign-up", json=bad)
    assert r.status_code == 422


@pytest.mark.parametrize(
    ("department", "role"),
    [
        ("sales", "manager"),
        ("sales", "employee"),
        ("production", "manager"),
        ("inventory", "employee"),
        ("purchasing", "manager"),
        ("finance", "employee"),
        ("hr", "manager"),
    ],
)
def test_signup_accepts_supported_department_role(client, department, role):
    payload = {
        **SIGNUP_PAYLOAD,
        "department": department,
        "role": role,
        "email": f"{department}.{role}@example.com",
        "username": f"{department}_{role}",
    }

    response = client.post("/api/v1/auth/sign-up", json=payload)

    assert response.status_code == 201
    assert response.json()["user"]["department"] == department
    assert response.json()["user"]["role"] == role


def test_signup_rejects_admin_department_without_role(client):
    payload = {**SIGNUP_PAYLOAD, "department": "admin"}
    payload.pop("role")

    response = client.post("/api/v1/auth/sign-up", json=payload)

    assert response.status_code == 422


def test_signup_rejects_admin_role(client):
    payload = {**SIGNUP_PAYLOAD, "role": "admin"}

    response = client.post("/api/v1/auth/sign-up", json=payload)

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# POST /auth/sign-in
# ---------------------------------------------------------------------------

def test_signin_with_valid_credentials(client):
    client.post("/api/v1/auth/sign-up", json=SIGNUP_PAYLOAD)
    r = client.post("/api/v1/auth/sign-in", json={"username": "alice_wonder", "password": "SecurePass1"})
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert body["user"]["username"] == "alice_wonder"


def test_signin_with_email_as_username(client):
    client.post("/api/v1/auth/sign-up", json=SIGNUP_PAYLOAD)
    r = client.post("/api/v1/auth/sign-in", json={"username": "alice@example.com", "password": "SecurePass1"})
    assert r.status_code == 200


def test_signin_wrong_password_rejected(client):
    client.post("/api/v1/auth/sign-up", json=SIGNUP_PAYLOAD)
    r = client.post("/api/v1/auth/sign-in", json={"username": "alice_wonder", "password": "WrongPass1"})
    assert r.status_code == 401


def test_signin_unknown_user_rejected(client):
    r = client.post("/api/v1/auth/sign-in", json={"username": "nobody", "password": "SomePass1"})
    assert r.status_code == 401


def test_signin_empty_password_rejected(client):
    r = client.post("/api/v1/auth/sign-in", json={"username": "alice_wonder", "password": ""})
    assert r.status_code == 422


# ---------------------------------------------------------------------------
# POST /auth/refresh
# ---------------------------------------------------------------------------

def test_refresh_returns_new_token(client, seed_admin, admin_headers):
    r = client.post("/api/v1/auth/refresh", headers=admin_headers)
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert body["user"]["user_id"] == str(seed_admin.user_id)


def test_refresh_without_token_rejected(client):
    r = client.post("/api/v1/auth/refresh")
    assert r.status_code == 401
