"""Inventory history API: CRUD and occurred_at filter."""

from uuid import uuid4


def test_get_inventory_history_by_id(client, inventory_headers, seed_inventory):
    """GET returns a single history row by log_inventory_id."""
    log_id = seed_inventory["log_inventory_id"]
    response = client.get(
        f"/api/v1/inventory/history/{log_id}",
        headers=inventory_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["log_inventory_id"] == str(log_id)
    assert "occurred_at" in body


def test_get_inventory_history_by_id_not_found(client, inventory_headers):
    """Unknown history id returns 404."""
    response = client.get(
        f"/api/v1/inventory/history/{uuid4()}",
        headers=inventory_headers,
    )
    assert response.status_code == 404


def test_get_all_inventory_history(client, inventory_headers, seed_inventory):
    """GET /history returns paginated rows."""
    response = client.get("/api/v1/inventory/history", headers=inventory_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 1
    assert len(body["items"]) >= 1
    assert body["skip"] == 0
    assert body["limit"] == 100


def test_create_inventory_history(client, inventory_headers, seed_inventory):
    """POST creates a history row for an existing lot."""
    inv_id = seed_inventory["inventory_id"]
    response = client.post(
        "/api/v1/inventory/history",
        headers=inventory_headers,
        json={
            "inventory_id": str(inv_id),
            "exit_quantity": 5,
            "previous_quantity": 75,
            "current_quantity": 70,
            "occurred_at": "2026-04-01T12:00:00Z",
            "reference_type": "manual",
            "reference_id": str(uuid4()),
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["occurred_at"] is not None
    assert body["reference_type"] == "manual"


def test_get_history_by_occurred_at(client, inventory_headers, seed_inventory):
    """Filter history by occurred_at range."""
    response = client.get(
        "/api/v1/inventory/history/filter/by-exit-date",
        headers=inventory_headers,
        params={"start_date": "2026-01-01T00:00:00Z"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 1
    assert len(body["items"]) >= 1


def test_edit_inventory_history(client, inventory_headers, seed_inventory):
    """PUT updates a history row."""
    log_id = seed_inventory["log_inventory_id"]
    response = client.put(
        f"/api/v1/inventory/history/{log_id}",
        headers=inventory_headers,
        json={"exit_quantity": 15},
    )
    assert response.status_code == 200
    assert response.json()["exit_quantity"] == 15


def test_delete_inventory_history(client, inventory_headers, seed_inventory):
    """DELETE removes a history row."""
    log_id = seed_inventory["log_inventory_id"]
    response = client.delete(
        f"/api/v1/inventory/history/{log_id}",
        headers=inventory_headers,
    )
    assert response.status_code == 204
