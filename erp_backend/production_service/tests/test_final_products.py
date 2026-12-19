"""Tests for final product endpoints."""

from unittest.mock import MagicMock, patch
from uuid import uuid4

from models import orm


def _make_final(db, **kwargs):
    row = orm.FinalProduct(
        raw_material_id=uuid4(),
        inventory_id=uuid4(),
        inventory_quantity=kwargs.get("inventory_quantity", 5.0),
        final_product_quantity=kwargs.get("final_product_quantity", 4.0),
        unit_cost=kwargs.get("unit_cost", 60.0),
        total_cost=kwargs.get("total_cost", 240.0),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


VALID_PAYLOAD = {
    "raw_material_id": str(uuid4()),
    "inventory_id": str(uuid4()),
    "inventory_quantity": 5.0,
    "final_product_quantity": 4.0,
    "unit_cost": 60.0,
    "total_cost": 240.0,
}


# ---------------------------------------------------------------------------
# GET /final-products
# ---------------------------------------------------------------------------

def test_list_empty(client, production_headers):
    r = client.get("/api/v1/final-products", headers=production_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["items"] == []
    assert body["total"] == 0


def test_list_returns_rows(client, db_session, production_headers):
    _make_final(db_session)
    r = client.get("/api/v1/final-products", headers=production_headers)
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 1
    assert body["total"] == 1


def test_list_requires_auth(client):
    r = client.get("/api/v1/final-products")
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# GET /final-products/{id}
# ---------------------------------------------------------------------------

def test_get_by_id(client, db_session, production_headers):
    row = _make_final(db_session)
    r = client.get(f"/api/v1/final-products/{row.final_product_id}", headers=production_headers)
    assert r.status_code == 200
    assert r.json()["final_product_id"] == str(row.final_product_id)


def test_get_by_id_not_found(client, production_headers):
    r = client.get(f"/api/v1/final-products/{uuid4()}", headers=production_headers)
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# POST /final-products
# ---------------------------------------------------------------------------

def test_create_happy_path(client, production_headers):
    with patch("api.final_products.consume_inventory", return_value={"new_quantity": 1.0}):
        r = client.post("/api/v1/final-products", json=VALID_PAYLOAD, headers=production_headers)
    assert r.status_code == 201
    body = r.json()
    assert body["final_product_quantity"] == 4.0
    assert body["total_cost"] == 240.0
    assert "created_at" in body


def test_create_persists(client, db_session, production_headers):
    with patch("api.final_products.consume_inventory", return_value={"new_quantity": 1.0}):
        r = client.post("/api/v1/final-products", json=VALID_PAYLOAD, headers=production_headers)
    assert r.status_code == 201
    assert r.json()["final_product_quantity"] == 4.0
    rows = db_session.query(orm.FinalProduct).all()
    assert len(rows) == 1


def test_create_502_on_service_down(client, db_session, production_headers):
    with patch("api.final_products.consume_inventory", side_effect=Exception("timeout")):
        r = client.post("/api/v1/final-products", json=VALID_PAYLOAD, headers=production_headers)
    assert r.status_code == 502
    assert db_session.query(orm.FinalProduct).count() == 0


def test_create_409_on_insufficient_stock(client, db_session, production_headers):
    import httpx
    mock_resp = MagicMock()
    mock_resp.status_code = 409
    mock_resp.content = b'{"detail":"Insufficient quantity"}'
    mock_resp.json.return_value = {"detail": "Insufficient quantity"}
    err = httpx.HTTPStatusError("409", request=MagicMock(), response=mock_resp)
    with patch("api.final_products.consume_inventory", side_effect=err):
        r = client.post("/api/v1/final-products", json=VALID_PAYLOAD, headers=production_headers)
    assert r.status_code == 409
    assert db_session.query(orm.FinalProduct).count() == 0


def test_create_requires_auth(client):
    r = client.post("/api/v1/final-products", json=VALID_PAYLOAD)
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# PUT /final-products/{id}
# ---------------------------------------------------------------------------

def test_update_final_product(client, db_session, production_headers):
    row = _make_final(db_session)
    r = client.put(
        f"/api/v1/final-products/{row.final_product_id}",
        json={"total_cost": 500.0},
        headers=production_headers,
    )
    assert r.status_code == 200
    assert r.json()["total_cost"] == 500.0


def test_update_blocks_frozen_inventory_fields(client, db_session, production_headers):
    row = _make_final(db_session)
    r = client.put(
        f"/api/v1/final-products/{row.final_product_id}",
        json={"inventory_id": str(uuid4())},
        headers=production_headers,
    )
    assert r.status_code == 400


def test_update_empty_body_rejected(client, db_session, production_headers):
    row = _make_final(db_session)
    r = client.put(f"/api/v1/final-products/{row.final_product_id}", json={}, headers=production_headers)
    assert r.status_code == 422


# ---------------------------------------------------------------------------
# DELETE /final-products/{id}
# ---------------------------------------------------------------------------

def test_delete_removes_row(client, db_session, production_headers):
    row = _make_final(db_session)
    fid = row.final_product_id
    r = client.delete(f"/api/v1/final-products/{fid}", headers=production_headers)
    assert r.status_code == 204
    assert db_session.query(orm.FinalProduct).filter_by(final_product_id=fid).first() is None


def test_delete_not_found(client, production_headers):
    r = client.delete(f"/api/v1/final-products/{uuid4()}", headers=production_headers)
    assert r.status_code == 404
