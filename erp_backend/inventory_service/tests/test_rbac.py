"""RBAC: inventory full access, production list-only, admin bypass."""


def test_get_all_inventory_without_token_returns_401(client):
    """Missing Authorization header is rejected."""
    response = client.get("/api/v1/inventory")
    assert response.status_code == 401


def test_get_all_inventory_inventory_allowed(client, inventory_headers):
    """Inventory department may list all inventory."""
    response = client.get("/api/v1/inventory", headers=inventory_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 0


def test_get_all_inventory_production_allowed(client, production_headers):
    """Production department may list all inventory."""
    response = client.get("/api/v1/inventory", headers=production_headers)
    assert response.status_code == 200


def test_get_all_inventory_admin_allowed(client, admin_headers):
    """Admin may list all inventory."""
    response = client.get("/api/v1/inventory", headers=admin_headers)
    assert response.status_code == 200


def test_get_all_inventory_purchasing_employee_forbidden(client, purchasing_headers):
    """Purchasing employee cannot list inventory."""
    response = client.get("/api/v1/inventory", headers=purchasing_headers)
    assert response.status_code == 403


def test_get_all_inventory_purchasing_manager_allowed(
    client, purchasing_manager_headers
):
    """Purchasing manager may list all inventory."""
    response = client.get("/api/v1/inventory", headers=purchasing_manager_headers)
    assert response.status_code == 200


def test_get_all_history_production_allowed(client, production_headers, seed_inventory):
    """Production may list all inventory history."""
    response = client.get("/api/v1/inventory/history", headers=production_headers)
    assert response.status_code == 200
    assert len(response.json()["items"]) >= 1


def test_create_inventory_production_forbidden(client, production_headers):
    """Production cannot create inventory."""
    from uuid import uuid4

    response = client.post(
        "/api/v1/inventory",
        headers=production_headers,
        json={"raw_material_id": str(uuid4()), "quantity": 10},
    )
    assert response.status_code == 403


def test_get_inventory_by_id_production_forbidden(client, production_headers, seed_inventory):
    """Production cannot fetch inventory by id."""
    inv_id = seed_inventory["inventory_id"]
    response = client.get(
        f"/api/v1/inventory/{inv_id}",
        headers=production_headers,
    )
    assert response.status_code == 403


def test_admin_can_create_inventory(client, admin_headers):
    """Admin may create inventory."""
    from uuid import uuid4

    response = client.post(
        "/api/v1/inventory",
        headers=admin_headers,
        json={"raw_material_id": str(uuid4()), "quantity": 5},
    )
    assert response.status_code == 201
