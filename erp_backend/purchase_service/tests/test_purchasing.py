"""Purchase operations API."""

from tests.conftest import PURCHASER_DISPLAY_NAME, TEST_USER_DISPLAY_NAME


def _purchase_payload(seed_catalog, **overrides):
    payload = {
        "raw_material_id": str(seed_catalog["raw_material_id"]),
        "provider_id": str(seed_catalog["provider_id"]),
        "purchaser_id": str(seed_catalog["purchaser_id"]),
        "quantity": 12,
        "unit_price": 8,
    }
    payload.update(overrides)
    return payload


def test_received_status_emits_inventory_notification(client, purchasing_headers, seed_catalog, monkeypatch):
    """Transition to received should call inventory notification and save link fields."""
    from uuid import UUID

    def _fake_emit(db, purchase):
        purchase.inventory_notification_id = UUID("c3d4e5f6-a789-0123-cdef-456789012399")
        purchase.inventory_notification_status = "pending_validation"
        db.commit()

    monkeypatch.setattr("api.purchasing._emit_inventory_notification", _fake_emit)

    created = client.post(
        "/api/v1/purchasing",
        headers=purchasing_headers,
        json=_purchase_payload(seed_catalog),
    ).json()

    to_confirmed = client.patch(
        f"/api/v1/purchasing/{created['operation_id']}/status",
        headers=purchasing_headers,
        json={"status": "confirmed"},
    )
    assert to_confirmed.status_code == 200

    to_received = client.patch(
        f"/api/v1/purchasing/{created['operation_id']}/status",
        headers=purchasing_headers,
        json={"status": "received"},
    )
    assert to_received.status_code == 200
    body = to_received.json()
    assert body["inventory_notification"]["status"] == "pending_validation"


def test_create_list_and_delete_purchase(client, purchasing_headers, seed_catalog):
    """Full flow: record purchase, list, get by id, delete."""
    payload = _purchase_payload(seed_catalog, quantity=50, unit_price=9.99)
    create = client.post("/api/v1/purchasing", headers=purchasing_headers, json=payload)
    assert create.status_code == 201
    op = create.json()
    assert op["quantity"] == 50
    assert op["purchaser_id"] == str(seed_catalog["purchaser_id"])
    assert op["purchaser_name"] == PURCHASER_DISPLAY_NAME
    assert op["created_by"] == TEST_USER_DISPLAY_NAME

    list_all = client.get("/api/v1/purchasing", headers=purchasing_headers)
    assert list_all.status_code == 200
    listed = list_all.json()
    assert listed["total"] == 1
    assert len(listed["items"]) == 1

    get_one = client.get(f"/api/v1/purchasing/{op['operation_id']}", headers=purchasing_headers)
    assert get_one.status_code == 200

    delete = client.delete(f"/api/v1/purchasing/{op['operation_id']}", headers=purchasing_headers)
    assert delete.status_code == 204

    empty = client.get("/api/v1/purchasing", headers=purchasing_headers).json()
    assert empty["total"] == 0
    assert empty["items"] == []


def test_purchase_invalid_raw_material_returns_400(client, purchasing_headers, seed_catalog):
    """Unknown raw_material id is rejected."""
    from uuid import uuid4

    response = client.post(
        "/api/v1/purchasing",
        headers=purchasing_headers,
        json=_purchase_payload(seed_catalog, raw_material_id=str(uuid4()), quantity=1, unit_price=1),
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Raw material not found"


def test_create_purchase_with_expiration_date(client, purchasing_headers, seed_catalog):
    """POST accepts optional expiration_date and returns it on read."""
    create = client.post(
        "/api/v1/purchasing",
        headers=purchasing_headers,
        json=_purchase_payload(seed_catalog, quantity=5, unit_price=2, expiration_date="2026-12-31T00:00:00Z"),
    )
    assert create.status_code == 201
    body = create.json()
    assert body["expiration_date"] is not None
    assert "2026-12-31" in body["expiration_date"]


def test_update_purchase_clear_expiration_date(client, purchasing_headers, seed_catalog):
    """PUT can clear expiration_date with explicit null while pending."""
    created = client.post(
        "/api/v1/purchasing",
        headers=purchasing_headers,
        json=_purchase_payload(seed_catalog, quantity=3, unit_price=1, expiration_date="2026-12-31T00:00:00Z"),
    ).json()

    updated = client.put(
        f"/api/v1/purchasing/{created['operation_id']}",
        headers=purchasing_headers,
        json={"expiration_date": None},
    )
    assert updated.status_code == 200
    assert updated.json()["expiration_date"] is None


def test_create_purchase_without_purchaser_returns_422(client, purchasing_headers, seed_catalog):
    """POST rejects missing purchaser."""
    response = client.post(
        "/api/v1/purchasing",
        headers=purchasing_headers,
        json={
            "raw_material_id": str(seed_catalog["raw_material_id"]),
            "provider_id": str(seed_catalog["provider_id"]),
            "quantity": 4,
            "unit_price": 3,
        },
    )
    assert response.status_code == 422


def test_list_purchase_with_null_purchaser(client, purchasing_headers, seed_catalog, db_session):
    """GET /purchasing accepts legacy rows with null purchaser."""
    from models import orm

    row = orm.Purchasing(
        raw_material_id=seed_catalog["raw_material_id"],
        provider_id=seed_catalog["provider_id"],
        quantity=1,
        unit_price=1,
    )
    db_session.add(row)
    db_session.commit()

    response = client.get("/api/v1/purchasing", headers=purchasing_headers)
    assert response.status_code == 200
    assert any(item["operation_id"] == str(row.operation_id) for item in response.json()["items"])


def test_update_purchase_quantity(client, purchasing_headers, seed_catalog):
    """PUT can update quantity on an existing operation."""
    create = client.post(
        "/api/v1/purchasing",
        headers=purchasing_headers,
        json=_purchase_payload(seed_catalog, quantity=10, unit_price=5),
    ).json()

    updated = client.put(
        f"/api/v1/purchasing/{create['operation_id']}",
        headers=purchasing_headers,
        json={"quantity": 25},
    )
    assert updated.status_code == 200
    assert updated.json()["quantity"] == 25
