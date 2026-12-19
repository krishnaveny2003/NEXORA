"""Tests for production export (Excel) endpoints."""

from uuid import uuid4

from models import orm


def _make_intermediary(db):
    row = orm.IntermediaryProduct(
        raw_material_id=uuid4(), inventory_id=uuid4(),
        inventory_quantity=10.0, intermediary_product_quantity=8.0,
        unit_cost=5.0, total_cost=40.0,
    )
    db.add(row); db.commit(); db.refresh(row)
    return row


def _make_final(db):
    row = orm.FinalProduct(
        raw_material_id=uuid4(), inventory_id=uuid4(),
        inventory_quantity=5.0, final_product_quantity=4.0,
        unit_cost=6.0, total_cost=24.0,
    )
    db.add(row); db.commit(); db.refresh(row)
    return row


XLSX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def test_export_intermediary_products(client, db_session, production_headers):
    _make_intermediary(db_session)
    r = client.get("/api/v1/export/intermediary-products", headers=production_headers)
    assert r.status_code == 200
    assert r.headers["content-type"] == XLSX_CONTENT_TYPE
    assert "intermediary_products_" in r.headers["content-disposition"]


def test_export_intermediary_products_empty(client, production_headers):
    r = client.get("/api/v1/export/intermediary-products", headers=production_headers)
    assert r.status_code == 200
    assert r.headers["content-type"] == XLSX_CONTENT_TYPE


def test_export_intermediary_requires_auth(client):
    r = client.get("/api/v1/export/intermediary-products")
    assert r.status_code == 401


def test_export_final_products(client, db_session, production_headers):
    _make_final(db_session)
    r = client.get("/api/v1/export/final-products", headers=production_headers)
    assert r.status_code == 200
    assert r.headers["content-type"] == XLSX_CONTENT_TYPE
    assert "final_products_" in r.headers["content-disposition"]


def test_export_final_products_requires_auth(client):
    r = client.get("/api/v1/export/final-products")
    assert r.status_code == 401


def test_export_waste(client, db_session, production_headers):
    inter = _make_intermediary(db_session)
    waste = orm.Waste(
        intermediary_product_id=inter.intermediary_product_id,
        quantity=1.0, price=2.0,
    )
    db_session.add(waste); db_session.commit()
    r = client.get("/api/v1/export/waste", headers=production_headers)
    assert r.status_code == 200
    assert r.headers["content-type"] == XLSX_CONTENT_TYPE
    assert "waste_" in r.headers["content-disposition"]


def test_export_waste_requires_auth(client):
    r = client.get("/api/v1/export/waste")
    assert r.status_code == 401
