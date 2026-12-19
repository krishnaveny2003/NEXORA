from uuid import uuid4


def test_internal_create_notification(client):
    payload = {
        "purchase_operation_id": str(uuid4()),
        "raw_material_id": str(uuid4()),
        "quantity_claimed": 5,
        "received_at": "2026-05-28T10:00:00Z",
    }
    response = client.post(
        "/api/v1/internal/notifications",
        json=payload,
        headers={"X-Service-Key": "change-me-in-production"},
    )
    assert response.status_code == 202
    body = response.json()
    assert body["notification_id"]
    assert body["status"] == "pending_validation"


def test_internal_create_notification_is_idempotent(client):
    payload = {
        "purchase_operation_id": str(uuid4()),
        "raw_material": str(uuid4()),  # legacy alias still accepted
        "quantity_claimed": 15,
        "provider_id": str(uuid4()),
        "unit_price": 2.5,
        "purchase_notes": "dock receipt",
        "expiration_date": "2026-12-31T00:00:00Z",
        "received_at": "2026-05-28T10:00:00Z",
    }
    headers = {"X-Service-Key": "change-me-in-production"}
    first = client.post("/api/v1/internal/notifications", json=payload, headers=headers)
    assert first.status_code == 202
    second = client.post("/api/v1/internal/notifications", json=payload, headers=headers)
    assert second.status_code == 202
    assert second.json()["notification_id"] == first.json()["notification_id"]


def test_approve_notification_creates_inventory_once(client, inventory_headers):
    payload = {
        "purchase_operation_id": str(uuid4()),
        "raw_material_id": str(uuid4()),
        "quantity_claimed": 20,
        "provider_id": str(uuid4()),
        "unit_price": 3,
        "purchase_notes": "dock",
        "received_at": "2026-05-28T10:00:00Z",
    }
    create = client.post(
        "/api/v1/internal/notifications",
        json=payload,
        headers={"X-Service-Key": "change-me-in-production"},
    )
    notification_id = create.json()["notification_id"]

    approve_payload = {"quantity_accepted": 18, "inventory_status": "released"}
    first = client.post(
        f"/api/v1/notifications/{notification_id}/approve",
        json=approve_payload,
        headers=inventory_headers,
    )
    assert first.status_code == 200
    inventory_id = first.json()["id"]

    second = client.post(
        f"/api/v1/notifications/{notification_id}/approve",
        json=approve_payload,
        headers=inventory_headers,
    )
    assert second.status_code == 200
    assert second.json()["id"] == inventory_id
