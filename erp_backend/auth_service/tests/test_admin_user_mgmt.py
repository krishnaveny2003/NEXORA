"""Admin user management: deactivate, reactivate, reset password."""

from uuid import uuid4


# ---------------------------------------------------------------------------
# PATCH /users/{id}/deactivate
# ---------------------------------------------------------------------------

def test_admin_deactivate_user(client, admin_headers, seed_admin, seed_user):
    r = client.patch(f"/api/v1/users/{seed_user.user_id}/deactivate", headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["is_active"] is False


def test_admin_deactivate_self_forbidden(client, admin_headers, seed_admin):
    r = client.patch(f"/api/v1/users/{seed_admin.user_id}/deactivate", headers=admin_headers)
    assert r.status_code == 400


def test_admin_deactivate_not_found(client, admin_headers, seed_admin):
    r = client.patch(f"/api/v1/users/{uuid4()}/deactivate", headers=admin_headers)
    assert r.status_code == 404


def test_admin_deactivate_employee_forbidden(client, employee_headers, seed_admin, seed_user):
    r = client.patch(f"/api/v1/users/{seed_admin.user_id}/deactivate", headers=employee_headers)
    assert r.status_code == 403


def test_deactivated_user_cannot_sign_in(client, admin_headers, seed_admin, seed_user):
    client.patch(f"/api/v1/users/{seed_user.user_id}/deactivate", headers=admin_headers)
    r = client.post("/api/v1/auth/sign-in", json={"username": "john_doe", "password": "UserPass1"})
    assert r.status_code == 403
    assert "deactivated" in r.json()["detail"]


# ---------------------------------------------------------------------------
# PATCH /users/{id}/reactivate
# ---------------------------------------------------------------------------

def test_admin_reactivate_user(client, admin_headers, seed_admin, seed_user):
    client.patch(f"/api/v1/users/{seed_user.user_id}/deactivate", headers=admin_headers)
    r = client.patch(f"/api/v1/users/{seed_user.user_id}/reactivate", headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["is_active"] is True


def test_reactivated_user_can_sign_in(client, admin_headers, seed_admin, seed_user):
    client.patch(f"/api/v1/users/{seed_user.user_id}/deactivate", headers=admin_headers)
    client.patch(f"/api/v1/users/{seed_user.user_id}/reactivate", headers=admin_headers)
    r = client.post("/api/v1/auth/sign-in", json={"username": "john_doe", "password": "UserPass1"})
    assert r.status_code == 200


def test_admin_reactivate_not_found(client, admin_headers, seed_admin):
    r = client.patch(f"/api/v1/users/{uuid4()}/reactivate", headers=admin_headers)
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# PATCH /users/{id}/password  (admin reset)
# ---------------------------------------------------------------------------

def test_admin_reset_password(client, admin_headers, seed_admin, seed_user):
    r = client.patch(
        f"/api/v1/users/{seed_user.user_id}/password",
        json={"new_password": "NewAdminSet1"},
        headers=admin_headers,
    )
    assert r.status_code == 204


def test_admin_reset_password_allows_signin_with_new_password(client, admin_headers, seed_admin, seed_user):
    client.patch(
        f"/api/v1/users/{seed_user.user_id}/password",
        json={"new_password": "NewAdminSet1"},
        headers=admin_headers,
    )
    r = client.post("/api/v1/auth/sign-in", json={"username": "john_doe", "password": "NewAdminSet1"})
    assert r.status_code == 200


def test_admin_reset_password_old_password_no_longer_works(client, admin_headers, seed_admin, seed_user):
    client.patch(
        f"/api/v1/users/{seed_user.user_id}/password",
        json={"new_password": "NewAdminSet1"},
        headers=admin_headers,
    )
    r = client.post("/api/v1/auth/sign-in", json={"username": "john_doe", "password": "UserPass1"})
    assert r.status_code == 401


def test_admin_reset_password_short_rejected(client, admin_headers, seed_admin, seed_user):
    r = client.patch(
        f"/api/v1/users/{seed_user.user_id}/password",
        json={"new_password": "short"},
        headers=admin_headers,
    )
    assert r.status_code == 422


def test_admin_reset_password_not_found(client, admin_headers, seed_admin):
    r = client.patch(
        f"/api/v1/users/{uuid4()}/password",
        json={"new_password": "NewAdminSet1"},
        headers=admin_headers,
    )
    assert r.status_code == 404


def test_admin_reset_password_employee_forbidden(client, employee_headers, seed_user, seed_admin):
    r = client.patch(
        f"/api/v1/users/{seed_admin.user_id}/password",
        json={"new_password": "NewAdminSet1"},
        headers=employee_headers,
    )
    assert r.status_code == 403
