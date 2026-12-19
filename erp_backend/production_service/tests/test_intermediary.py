"""Tests for intermediary product endpoints."""

from unittest.mock import MagicMock, patch
from uuid import uuid4

from conftest import make_access_token
from models.auth_enums import Department, Role
from models import orm


def _make_intermediary(db, **kwargs):
    inv_id = uuid4()
    row = orm.IntermediaryProduct(
        raw_material_id=uuid4(),
        inventory_id=inv_id,
        inventory_quantity=kwargs.get("inventory_quantity", 10.0),
        intermediary_product_quantity=kwargs.get("intermediary_product_quantity", 8.0),
        unit_cost=kwargs.get("unit_cost", 50.0),
        total_cost=kwargs.get("total_cost", 400.0),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


# ---------------------------------------------------------------------------
# GET /intermediary-products
# ---------------------------------------------------------------------------

def test_list_returns_empty_initially(client, production_headers):
    r = client.get("/api/v1/intermediary-products", headers=production_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["items"] == []
    assert body["total"] == 0
    assert body["skip"] == 0
    assert body["limit"] == 100


def test_list_returns_created_records(client, db_session, production_headers):
    _make_intermediary(db_session)
    _make_intermediary(db_session)
    r = client.get("/api/v1/intermediary-products", headers=production_headers)
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 2
    assert body["total"] == 2


def test_list_requires_auth(client):
    r = client.get("/api/v1/intermediary-products")
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# GET /intermediary-products/{id}
# ---------------------------------------------------------------------------

def test_get_by_id(client, db_session, production_headers):
    row = _make_intermediary(db_session)
    r = client.get(f"/api/v1/intermediary-products/{row.intermediary_product_id}", headers=production_headers)
    assert r.status_code == 200
    assert r.json()["intermediary_product_id"] == str(row.intermediary_product_id)


def test_get_by_id_not_found(client, production_headers):
    r = client.get(f"/api/v1/intermediary-products/{uuid4()}", headers=production_headers)
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# POST /intermediary-products
# ---------------------------------------------------------------------------

VALID_PAYLOAD = {
    "raw_material_id": str(uuid4()),
    "inventory_id": str(uuid4()),
    "inventory_quantity": 10.0,
    "intermediary_product_quantity": 8.0,
    "unit_cost": 50.0,
    "total_cost": 400.0,
}


def test_create_happy_path(client, production_headers):
    """Successful creation when inventory consume succeeds."""
    with patch("api.intermediary.consume_inventory", return_value={"new_quantity": 0.0}):
        r = client.post("/api/v1/intermediary-products", json=VALID_PAYLOAD, headers=production_headers)
    assert r.status_code == 201
    body = r.json()
    assert body["inventory_quantity"] == 10.0
    assert body["unit_cost"] == 50.0
    assert "created_at" in body


def test_create_persists_to_db(client, db_session, production_headers):
    with patch("api.intermediary.consume_inventory", return_value={"new_quantity": 0.0}):
        r = client.post("/api/v1/intermediary-products", json=VALID_PAYLOAD, headers=production_headers)
    assert r.status_code == 201
    assert r.json()["total_cost"] == 400.0
    rows = db_session.query(orm.IntermediaryProduct).all()
    assert len(rows) == 1
    assert rows[0].total_cost == 400.0


def test_create_fails_if_inventory_service_unavailable(client, db_session, production_headers):
    """502 when inventory service cannot be reached; production row compensated."""
    with patch("api.intermediary.consume_inventory", side_effect=Exception("connection refused")):
        r = client.post("/api/v1/intermediary-products", json=VALID_PAYLOAD, headers=production_headers)
    assert r.status_code == 502
    assert db_session.query(orm.IntermediaryProduct).count() == 0


def test_create_fails_if_insufficient_stock(client, db_session, production_headers):
    """409 propagated from inventory when stock is insufficient; row deleted."""
    import httpx
    mock_response = MagicMock()
    mock_response.status_code = 409
    mock_response.content = b'{"detail":"Insufficient quantity"}'
    mock_response.json.return_value = {"detail": "Insufficient quantity"}
    err = httpx.HTTPStatusError("409", request=MagicMock(), response=mock_response)
    with patch("api.intermediary.consume_inventory", side_effect=err):
        r = client.post("/api/v1/intermediary-products", json=VALID_PAYLOAD, headers=production_headers)
    assert r.status_code == 409
    assert db_session.query(orm.IntermediaryProduct).count() == 0


def test_create_fails_if_lot_not_found(client, db_session, production_headers):
    """Non-409 inventory errors map to 502; production row compensated."""
    import httpx
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_response.content = b'{"detail":"Not found"}'
    mock_response.json.return_value = {"detail": "Not found"}
    err = httpx.HTTPStatusError("404", request=MagicMock(), response=mock_response)
    with patch("api.intermediary.consume_inventory", side_effect=err):
        r = client.post("/api/v1/intermediary-products", json=VALID_PAYLOAD, headers=production_headers)
    assert r.status_code == 502
    assert db_session.query(orm.IntermediaryProduct).count() == 0


def test_create_requires_auth(client):
    r = client.post("/api/v1/intermediary-products", json=VALID_PAYLOAD)
    assert r.status_code == 401


def test_create_forbidden_for_sales(client):
    token = make_access_token(Department.sales, Role.employee)
    headers = {"Authorization": f"Bearer {token}"}
    with patch("api.intermediary.consume_inventory", return_value={}):
        r = client.post("/api/v1/intermediary-products", json=VALID_PAYLOAD, headers=headers)
    assert r.status_code == 403


# ---------------------------------------------------------------------------
# PUT /intermediary-products/{id}
# ---------------------------------------------------------------------------

def test_update_fields(client, db_session, production_headers):
    row = _make_intermediary(db_session)
    update = {"unit_cost": 99.0, "total_cost": 792.0}
    r = client.put(
        f"/api/v1/intermediary-products/{row.intermediary_product_id}",
        json=update,
        headers=production_headers,
    )
    assert r.status_code == 200
    assert r.json()["unit_cost"] == 99.0


def test_update_blocks_frozen_inventory_fields(client, db_session, production_headers):
    row = _make_intermediary(db_session)
    r = client.put(
        f"/api/v1/intermediary-products/{row.intermediary_product_id}",
        json={"inventory_quantity": 99.0},
        headers=production_headers,
    )
    assert r.status_code == 400


def test_update_empty_body_rejected(client, db_session, production_headers):
    row = _make_intermediary(db_session)
    r = client.put(
        f"/api/v1/intermediary-products/{row.intermediary_product_id}",
        json={},
        headers=production_headers,
    )
    assert r.status_code == 422


def test_update_not_found(client, production_headers):
    r = client.put(
        f"/api/v1/intermediary-products/{uuid4()}",
        json={"unit_cost": 1.0},
        headers=production_headers,
    )
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# DELETE /intermediary-products/{id}
# ---------------------------------------------------------------------------

def test_delete_removes_record(client, db_session, production_headers):
    row = _make_intermediary(db_session)
    r = client.delete(
        f"/api/v1/intermediary-products/{row.intermediary_product_id}",
        headers=production_headers,
    )
    assert r.status_code == 204
    assert db_session.query(orm.IntermediaryProduct).count() == 0


def test_delete_not_found(client, production_headers):
    r = client.delete(f"/api/v1/intermediary-products/{uuid4()}", headers=production_headers)
    assert r.status_code == 404
