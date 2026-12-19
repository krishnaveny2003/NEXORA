"""RBAC: who can call which purchase endpoints."""


def test_list_raw_materials_without_token_returns_401(client):
    """Missing Authorization header is rejected."""
    response = client.get("/api/v1/raw-materials")
    assert response.status_code == 401


def test_list_raw_materials_purchasing_allowed(client, purchasing_headers):
    """Purchasing department may list raw materials."""
    response = client.get("/api/v1/raw-materials", headers=purchasing_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 0


def test_list_raw_materials_inventory_manager_allowed(
    client, inventory_manager_headers
):
    """Inventory manager may list raw materials (RBAC exception)."""
    response = client.get("/api/v1/raw-materials", headers=inventory_manager_headers)
    assert response.status_code == 200


def test_list_raw_materials_inventory_employee_forbidden(
    client, inventory_employee_headers
):
    """Inventory employee cannot list raw materials."""
    response = client.get("/api/v1/raw-materials", headers=inventory_employee_headers)
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Purchasing department or inventory manager role required"
    )


def test_create_provider_inventory_manager_forbidden(
    client, inventory_manager_headers
):
    """Inventory manager cannot create providers (purchasing only)."""
    response = client.post(
        "/api/v1/providers",
        headers=inventory_manager_headers,
        json={"first_name": "X", "last_name": "Y"},
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "Purchasing department required"


def test_list_providers_without_auth_returns_401(client):
    """Providers endpoints require a Bearer token."""
    response = client.get("/api/v1/providers")
    assert response.status_code == 401


def test_invalid_token_returns_401(client):
    """Malformed JWT is rejected."""
    response = client.get(
        "/api/v1/raw-materials",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert response.status_code == 401


def test_admin_can_list_raw_materials_any_department(client, admin_headers):
    """Admin bypasses department check on GetAllRawMaterial."""
    response = client.get("/api/v1/raw-materials", headers=admin_headers)
    assert response.status_code == 200


def test_admin_can_access_purchasing_endpoints(client, admin_headers):
    """Admin bypasses purchasing department on providers and purchasing."""
    assert (
        client.get("/api/v1/providers", headers=admin_headers).status_code == 200
    )
    assert (
        client.get("/api/v1/purchasing", headers=admin_headers).status_code == 200
    )


def test_admin_can_create_provider(client, admin_headers):
    """Admin may create providers even when department is not purchasing."""
    response = client.post(
        "/api/v1/providers",
        headers=admin_headers,
        json={"first_name": "AdminCo", "last_name": "Global"},
    )
    assert response.status_code == 201


def test_token_missing_claims_returns_401(client):
    """JWT without department/role claims is rejected (re-login required)."""
    from config import get_settings
    from jose import jwt

    settings = get_settings()
    token = jwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000099"},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    response = client.get(
        "/api/v1/raw-materials",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401
