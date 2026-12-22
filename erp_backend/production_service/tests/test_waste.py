"""Tests for waste endpoints."""

from uuid import uuid4

from models import orm


def _make_intermediary(db):
    row = orm.IntermediaryProduct(
        raw_material_id=uuid4(), inventory_id=uuid4(),
        inventory_quantity=10.0, intermediary_product_quantity=8.0,
        unit_cost=50.0, total_cost=400.0,
    )
    db.add(row); db.commit(); db.refresh(row)
    return row


def _make_final(db):
    row = orm.FinalProduct(
        raw_material_id=uuid4(), inventory_id=uuid4(),
        inventory_quantity=5.0, final_product_quantity=4.0,
        unit_cost=60.0, total_cost=240.0,
    )
    db.add(row); db.commit(); db.refresh(row)
    return row


def _make_waste(db, inter_id=None, final_id=None):
    if inter_id is None and final_id is None:
        inter_id = _make_intermediary(db).intermediary_product_id
    row = orm.Waste(
        intermediary_product_id=inter_id,
        final_product_id=final_id,
        quantity=2.0,
        price=10.0,
    )
    db.add(row); db.commit(); db.refresh(row)
    return row


# ---------------------------------------------------------------------------
# GET /waste
# ---------------------------------------------------------------------------

def test_list_waste_empty(client, production_headers):
    r = client.get("/api/v1/waste", headers=production_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["items"] == []
    assert body["total"] == 0


def test_list_waste_returns_rows(client, db_session, production_headers):
    _make_waste(db_session)
    r = client.get("/api/v1/waste", headers=production_headers)
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 1
    assert body["total"] == 1


def test_list_requires_auth(client):
    r = client.get("/api/v1/waste")
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# POST /waste
# ---------------------------------------------------------------------------

def test_create_waste_without_link_rejected(client, production_headers):
    """Schema requires at least one of intermediary_product_id or final_product_id."""
    payload = {"quantity": 1.5, "price": 7.0}
    r = client.post("/api/v1/waste", json=payload, headers=production_headers)
    assert r.status_code == 422


def test_create_waste_with_intermediary(client, db_session, production_headers):
    inter = _make_intermediary(db_session)
    payload = {
        "intermediary_product_id": str(inter.intermediary_product_id),
        "quantity": 2.0,
        "price": 5.0,
    }
    r = client.post("/api/v1/waste", json=payload, headers=production_headers)
    assert r.status_code == 201
    assert r.json()["intermediary_product_id"] == str(inter.intermediary_product_id)


def test_create_waste_with_final(client, db_session, production_headers):
    final = _make_final(db_session)
    payload = {
        "final_product_id": str(final.final_product_id),
        "quantity": 1.0,
        "price": 3.0,
    }
    r = client.post("/api/v1/waste", json=payload, headers=production_headers)
    assert r.status_code == 201
    assert r.json()["final_product_id"] == str(final.final_product_id)


def test_create_waste_invalid_intermediary_ref(client, production_headers):
    payload = {"intermediary_product_id": str(uuid4()), "quantity": 1.0, "price": 3.0}
    r = client.post("/api/v1/waste", json=payload, headers=production_headers)
    assert r.status_code == 404


def test_create_waste_invalid_final_ref(client, production_headers):
    payload = {"final_product_id": str(uuid4()), "quantity": 1.0, "price": 3.0}
    r = client.post("/api/v1/waste", json=payload, headers=production_headers)
    assert r.status_code == 404


def test_create_waste_negative_quantity_rejected(client, production_headers):
    payload = {"quantity": -1.0, "price": 5.0, "intermediary_product_id": str(uuid4())}
    r = client.post("/api/v1/waste", json=payload, headers=production_headers)
    assert r.status_code == 422


def test_create_waste_requires_auth(client):
    r = client.post("/api/v1/waste", json={"quantity": 1.0, "price": 5.0})
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# GET /waste/{id}
# ---------------------------------------------------------------------------

def test_get_waste_by_id(client, db_session, production_headers):
    row = _make_waste(db_session)
    r = client.get(f"/api/v1/waste/{row.waste_id}", headers=production_headers)
    assert r.status_code == 200
    assert r.json()["waste_id"] == str(row.waste_id)


def test_get_waste_not_found(client, production_headers):
    r = client.get(f"/api/v1/waste/{uuid4()}", headers=production_headers)
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# PUT /waste/{id}
# ---------------------------------------------------------------------------

def test_update_waste(client, db_session, production_headers):
    row = _make_waste(db_session)
    r = client.put(f"/api/v1/waste/{row.waste_id}", json={"quantity": 5.0}, headers=production_headers)
    assert r.status_code == 200
    assert r.json()["quantity"] == 5.0


def test_update_waste_empty_body_rejected(client, db_session, production_headers):
    row = _make_waste(db_session)
    r = client.put(f"/api/v1/waste/{row.waste_id}", json={}, headers=production_headers)
    assert r.status_code == 422


# ---------------------------------------------------------------------------
# DELETE /waste/{id}
# ---------------------------------------------------------------------------

def test_delete_waste(client, db_session, production_headers):
    inter = _make_intermediary(db_session)
    row = _make_waste(db_session, inter_id=inter.intermediary_product_id)
    r = client.delete(f"/api/v1/waste/{row.waste_id}", headers=production_headers)
    assert r.status_code == 204
    assert db_session.query(orm.Waste).count() == 0


def test_delete_waste_not_found(client, production_headers):
    r = client.delete(f"/api/v1/waste/{uuid4()}", headers=production_headers)
    assert r.status_code == 404
