"""Inventory API: CRUD and entry-date filter."""

from uuid import uuid4


def test_create_inventory(client, inventory_headers):
    """POST creates a new inventory row."""
    response = client.post(
        "/api/v1/inventory",
        headers=inventory_headers,
        json={"raw_material_id": str(uuid4()), "quantity": 250},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["quantity"] == 250
    assert body["entry_date"] is not None
    assert "raw_material_id" in body


def test_get_inventory_by_id(client, inventory_headers, seed_inventory):
    """Return a seeded inventory row by primary key."""
    inv_id = seed_inventory["inventory_id"]
    response = client.get(f"/api/v1/inventory/{inv_id}", headers=inventory_headers)
    assert response.status_code == 200
    assert response.json()["id"] == str(inv_id)


def test_get_inventory_by_id_not_found(client, inventory_headers):
    """Unknown inventory id returns 404."""
    response = client.get(f"/api/v1/inventory/{uuid4()}", headers=inventory_headers)
    assert response.status_code == 404


def test_get_all_inventory_returns_seeded_rows(client, inventory_headers, seed_inventory):
    """List endpoint returns paginated rows."""
    response = client.get("/api/v1/inventory", headers=inventory_headers)
    assert response.status_code == 200
    body = response.json()
    assert "items" in body
    assert body["total"] >= 1
    assert body["skip"] == 0
    assert body["limit"] == 100
    assert len(body["items"]) >= 1


def test_get_inventory_by_entry_date(client, inventory_headers, seed_inventory):
    """Filter inventory by entry_date range."""
    response = client.get(
        "/api/v1/inventory/filter/by-entry-date",
        headers=inventory_headers,
        params={"start_date": "2026-01-01T00:00:00Z", "end_date": "2026-12-31T23:59:59Z"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 1
    assert len(body["items"]) >= 1


def test_edit_inventory(client, inventory_headers, seed_inventory):
    """PUT updates quantity on an inventory row."""
    inv_id = seed_inventory["inventory_id"]
    response = client.put(
        f"/api/v1/inventory/{inv_id}",
        headers=inventory_headers,
        json={"quantity": 75},
    )
    assert response.status_code == 200
    assert response.json()["quantity"] == 75


def test_edit_inventory_status_transition(client, inventory_headers, seed_inventory):
    """PUT validates allowed status transitions."""
    inv_id = seed_inventory["inventory_id"]
    # seed starts as quarantine (default)
    ok = client.put(
        f"/api/v1/inventory/{inv_id}",
        headers=inventory_headers,
        json={"status": "released"},
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "released"

    bad = client.put(
        f"/api/v1/inventory/{inv_id}",
        headers=inventory_headers,
        json={"status": "consumed"},
    )
    assert bad.status_code == 409
    assert "Invalid status transition" in bad.json()["detail"]


def test_delete_inventory(client, inventory_headers, seed_inventory):
    """DELETE removes inventory and cascades history."""
    inv_id = seed_inventory["inventory_id"]
    response = client.delete(f"/api/v1/inventory/{inv_id}", headers=inventory_headers)
    assert response.status_code == 204
    assert client.get(f"/api/v1/inventory/{inv_id}", headers=inventory_headers).status_code == 404
