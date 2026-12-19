"""Auth service: /users/me profile endpoints (username, password, role, dept, name)."""

from models.orm import Department, Role


# ---------------------------------------------------------------------------
# GET /users/me/by-username/{username}
# ---------------------------------------------------------------------------

def test_get_own_profile_by_username(client, seed_user, employee_headers):
    r = client.get("/api/v1/users/me/by-username/john_doe", headers=employee_headers)
    assert r.status_code == 200
    assert r.json()["username"] == "john_doe"


def test_get_other_user_by_username_as_admin(client, seed_admin, seed_user, admin_headers):
    r = client.get(f"/api/v1/users/me/by-username/{seed_user.username}", headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["user_id"] == str(seed_user.user_id)


def test_get_other_user_by_username_as_employee_forbidden(client, seed_admin, seed_user, employee_headers):
    r = client.get(f"/api/v1/users/me/by-username/{seed_admin.username}", headers=employee_headers)
    assert r.status_code == 403


def test_get_by_username_not_found_as_admin(client, seed_admin, admin_headers):
    r = client.get("/api/v1/users/me/by-username/nonexistent_xyz", headers=admin_headers)
    assert r.status_code == 404


def test_get_by_username_no_auth(client):
    r = client.get("/api/v1/users/me/by-username/someone")
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# PATCH /users/me/username
# ---------------------------------------------------------------------------

def test_change_username(client, seed_user, employee_headers):
    r = client.patch("/api/v1/users/me/username", json={"username": "john_new"}, headers=employee_headers)
    assert r.status_code == 200
    assert r.json()["username"] == "john_new"


def test_change_username_too_short(client, seed_user, employee_headers):
    r = client.patch("/api/v1/users/me/username", json={"username": "ab"}, headers=employee_headers)
    assert r.status_code == 422


def test_change_username_duplicate_rejected(client, seed_admin, seed_user, employee_headers):
    r = client.patch("/api/v1/users/me/username", json={"username": seed_admin.username}, headers=employee_headers)
    assert r.status_code == 409


def test_change_username_no_auth(client):
    r = client.patch("/api/v1/users/me/username", json={"username": "new_name"})
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# PATCH /users/me/password
# ---------------------------------------------------------------------------

def test_change_password(client, seed_user, employee_headers):
    r = client.patch(
        "/api/v1/users/me/password",
        json={"current_password": "UserPass1", "new_password": "NewPass123"},
        headers=employee_headers,
    )
    assert r.status_code == 204


def test_change_password_wrong_current(client, seed_user, employee_headers):
    r = client.patch(
        "/api/v1/users/me/password",
        json={"current_password": "WrongPass1", "new_password": "NewPass123"},
        headers=employee_headers,
    )
    assert r.status_code == 400


def test_change_password_new_too_short(client, seed_user, employee_headers):
    r = client.patch(
        "/api/v1/users/me/password",
        json={"current_password": "UserPass1", "new_password": "short"},
        headers=employee_headers,
    )
    assert r.status_code == 422


# ---------------------------------------------------------------------------
# PATCH /users/me/role
# ---------------------------------------------------------------------------

def test_change_own_role(client, seed_user, employee_headers):
    r = client.patch("/api/v1/users/me/role", json={"role": "admin"}, headers=employee_headers)
    assert r.status_code == 200
    assert r.json()["role"] == "admin"


def test_change_role_no_auth(client):
    r = client.patch("/api/v1/users/me/role", json={"role": "admin"})
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# PATCH /users/me/department
# ---------------------------------------------------------------------------

def test_change_own_department(client, seed_user, employee_headers):
    r = client.patch("/api/v1/users/me/department", json={"department": "purchasing"}, headers=employee_headers)
    assert r.status_code == 200
    assert r.json()["department"] == "purchasing"


def test_change_department_no_auth(client):
    r = client.patch("/api/v1/users/me/department", json={"department": "purchasing"})
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# PATCH /users/me/name
# ---------------------------------------------------------------------------

def test_change_first_name(client, seed_user, employee_headers):
    r = client.patch("/api/v1/users/me/name", json={"first_name": "Johnny"}, headers=employee_headers)
    assert r.status_code == 200
    assert r.json()["first_name"] == "Johnny"


def test_change_last_name(client, seed_user, employee_headers):
    r = client.patch("/api/v1/users/me/name", json={"last_name": "Smithson"}, headers=employee_headers)
    assert r.status_code == 200
    assert r.json()["last_name"] == "Smithson"


def test_change_both_names(client, seed_user, employee_headers):
    r = client.patch("/api/v1/users/me/name", json={"first_name": "Jim", "last_name": "Bean"}, headers=employee_headers)
    assert r.status_code == 200
    assert r.json()["first_name"] == "Jim"
    assert r.json()["last_name"] == "Bean"


def test_change_name_empty_body_rejected(client, seed_user, employee_headers):
    r = client.patch("/api/v1/users/me/name", json={}, headers=employee_headers)
    assert r.status_code == 400


# ---------------------------------------------------------------------------
# PATCH /users/{user_id}/role  (admin directory endpoint)
# ---------------------------------------------------------------------------

def test_admin_update_user_role(client, seed_admin, seed_user, admin_headers):
    r = client.patch(f"/api/v1/users/{seed_user.user_id}/role", json={"role": "admin"}, headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["role"] == "admin"


def test_admin_update_user_role_not_found(client, seed_admin, admin_headers):
    from uuid import uuid4
    r = client.patch(f"/api/v1/users/{uuid4()}/role", json={"role": "admin"}, headers=admin_headers)
    assert r.status_code == 404


def test_admin_update_user_role_forbidden_for_employee(client, seed_user, employee_headers):
    r = client.patch(f"/api/v1/users/{seed_user.user_id}/role", json={"role": "admin"}, headers=employee_headers)
    assert r.status_code == 403


# ---------------------------------------------------------------------------
# PATCH /users/{user_id}/department  (admin directory endpoint)
# ---------------------------------------------------------------------------

def test_admin_update_user_department(client, seed_admin, seed_user, admin_headers):
    r = client.patch(f"/api/v1/users/{seed_user.user_id}/department", json={"department": "inventory"}, headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["department"] == "inventory"


def test_admin_update_user_department_not_found(client, seed_admin, admin_headers):
    from uuid import uuid4
    r = client.patch(f"/api/v1/users/{uuid4()}/department", json={"department": "inventory"}, headers=admin_headers)
    assert r.status_code == 404
