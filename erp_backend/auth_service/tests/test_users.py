"""Auth service: admin user management endpoints."""

from uuid import uuid4


# ── GET /users ────────────────────────────────────────────────────────────────

def test_list_users_returns_all(client, admin_headers, seed_admin, seed_user):
    response = client.get("/api/v1/users", headers=admin_headers)
    assert response.status_code == 200
    ids = [u["user_id"] for u in response.json()]
    assert str(seed_admin.user_id) in ids
    assert str(seed_user.user_id) in ids


def test_list_users_employee_forbidden(client, employee_headers, seed_user):
    response = client.get("/api/v1/users", headers=employee_headers)
    assert response.status_code == 403


def test_list_users_no_auth(client):
    response = client.get("/api/v1/users")
    assert response.status_code == 401


# ── GET /users/{user_id} ──────────────────────────────────────────────────────

def test_get_user_by_id(client, admin_headers, seed_admin, seed_user):
    response = client.get(f"/api/v1/users/{seed_user.user_id}", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["user_id"] == str(seed_user.user_id)
    assert body["username"] == "john_doe"
    assert "password_hash" not in body


def test_get_user_by_id_not_found(client, admin_headers, seed_admin):
    response = client.get(f"/api/v1/users/{uuid4()}", headers=admin_headers)
    assert response.status_code == 404


def test_get_user_by_id_employee_forbidden(client, employee_headers, seed_user):
    response = client.get(f"/api/v1/users/{seed_user.user_id}", headers=employee_headers)
    assert response.status_code == 403


# ── POST /users/admin/create ──────────────────────────────────────────────────

def test_admin_create_user(client, admin_headers, seed_admin):
    payload = {
        "first_name": "Alice",
        "last_name": "Smith",
        "email": "alice@test.com",
        "username": "alice_smith",
        "password": "SecurePass1",
        "department": "purchasing",
        "role": "employee",
    }
    response = client.post("/api/v1/users/admin/create", headers=admin_headers, json=payload)
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "alice_smith"
    assert body["department"] == "purchasing"
    assert body["role"] == "employee"
    assert "password_hash" not in body


def test_admin_create_user_duplicate_email(client, admin_headers, seed_admin, seed_user):
    payload = {
        "first_name": "Bob",
        "last_name": "Jones",
        "email": "john@test.com",
        "username": "bob_jones",
        "password": "SecurePass1",
        "department": "sales",
        "role": "employee",
    }
    response = client.post("/api/v1/users/admin/create", headers=admin_headers, json=payload)
    assert response.status_code == 409


def test_admin_create_user_duplicate_username(client, admin_headers, seed_admin, seed_user):
    payload = {
        "first_name": "Bob",
        "last_name": "Jones",
        "email": "bob@test.com",
        "username": "john_doe",
        "password": "SecurePass1",
        "department": "sales",
        "role": "employee",
    }
    response = client.post("/api/v1/users/admin/create", headers=admin_headers, json=payload)
    assert response.status_code == 409


def test_admin_create_user_weak_password(client, admin_headers, seed_admin):
    payload = {
        "first_name": "Bob",
        "last_name": "Jones",
        "email": "bob@test.com",
        "username": "bob_jones",
        "password": "short",
        "department": "sales",
        "role": "employee",
    }
    response = client.post("/api/v1/users/admin/create", headers=admin_headers, json=payload)
    assert response.status_code == 422


def test_admin_create_rejects_second_admin(client, admin_headers, seed_admin):
    payload = {
        "first_name": "Second",
        "last_name": "Admin",
        "email": "second-admin@test.com",
        "username": "second_admin",
        "password": "SecurePass1",
        "department": "admin",
        "role": "admin",
    }

    response = client.post("/api/v1/users/admin/create", headers=admin_headers, json=payload)

    assert response.status_code == 409


def test_admin_cannot_assign_admin_role_to_second_user(
    client, admin_headers, seed_admin, seed_user
):
    response = client.patch(
        f"/api/v1/users/{seed_user.user_id}/role",
        headers=admin_headers,
        json={"role": "admin"},
    )

    assert response.status_code == 409


def test_admin_create_user_employee_forbidden(client, employee_headers, seed_user):
    payload = {
        "first_name": "Alice",
        "last_name": "Smith",
        "email": "alice@test.com",
        "username": "alice_smith",
        "password": "SecurePass1",
        "department": "purchasing",
        "role": "employee",
    }
    response = client.post("/api/v1/users/admin/create", headers=employee_headers, json=payload)
    assert response.status_code == 403


# ── DELETE /users/{user_id} ───────────────────────────────────────────────────

def test_admin_delete_user(client, admin_headers, seed_admin, seed_user):
    response = client.delete(f"/api/v1/users/{seed_user.user_id}", headers=admin_headers)
    assert response.status_code == 204

    # Confirm it's gone
    response = client.get(f"/api/v1/users/{seed_user.user_id}", headers=admin_headers)
    assert response.status_code == 404


def test_admin_delete_self_forbidden(client, admin_headers, seed_admin):
    response = client.delete(f"/api/v1/users/{seed_admin.user_id}", headers=admin_headers)
    assert response.status_code == 400


def test_admin_delete_not_found(client, admin_headers, seed_admin):
    response = client.delete(f"/api/v1/users/{uuid4()}", headers=admin_headers)
    assert response.status_code == 404


def test_admin_delete_employee_forbidden(client, employee_headers, seed_user, seed_admin):
    response = client.delete(f"/api/v1/users/{seed_admin.user_id}", headers=employee_headers)
    assert response.status_code == 403


def test_admin_delete_no_auth(client, seed_user):
    response = client.delete(f"/api/v1/users/{seed_user.user_id}")
    assert response.status_code == 401
