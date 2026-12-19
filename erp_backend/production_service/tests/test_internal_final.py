"""Tests for internal final-product consume/restore endpoints."""

from uuid import uuid4

from models import orm


def _make_final(db, qty=10.0):
    row = orm.FinalProduct(
        raw_material_id=uuid4(),
        inventory_id=uuid4(),
        inventory_quantity=5.0,
        final_product_quantity=qty,
        unit_cost=60.0,
        total_cost=240.0,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def test_consume_decrements_and_writes_history(client, db_session, internal_headers):
    row = _make_final(db_session, qty=10.0)
    r = client.post(
        f"/api/v1/internal/final-products/{row.final_product_id}/consume",
        json={"quantity": 3.0, "reference_type": "sale"},
        headers=internal_headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["exit_quantity"] == 3.0
    assert body["previous_quantity"] == 10.0
    assert body["current_quantity"] == 7.0
    db_session.refresh(row)
    assert row.final_product_quantity == 7.0
    assert db_session.query(orm.FinalHistory).count() == 1


def test_consume_insufficient_returns_409(client, db_session, internal_headers):
    row = _make_final(db_session, qty=2.0)
    r = client.post(
        f"/api/v1/internal/final-products/{row.final_product_id}/consume",
        json={"quantity": 5.0},
        headers=internal_headers,
    )
    assert r.status_code == 409


def test_consume_requires_service_key(client, db_session):
    row = _make_final(db_session)
    r = client.post(
        f"/api/v1/internal/final-products/{row.final_product_id}/consume",
        json={"quantity": 1.0},
    )
    assert r.status_code == 401


def test_restore_increments_with_negative_exit(client, db_session, internal_headers):
    row = _make_final(db_session, qty=7.0)
    r = client.post(
        f"/api/v1/internal/final-products/{row.final_product_id}/restore",
        json={"quantity": 2.0},
        headers=internal_headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["exit_quantity"] == -2.0
    assert body["previous_quantity"] == 7.0
    assert body["current_quantity"] == 9.0
    db_session.refresh(row)
    assert row.final_product_quantity == 9.0


def test_restore_requires_service_key(client, db_session):
    row = _make_final(db_session)
    r = client.post(
        f"/api/v1/internal/final-products/{row.final_product_id}/restore",
        json={"quantity": 1.0},
    )
    assert r.status_code == 401
