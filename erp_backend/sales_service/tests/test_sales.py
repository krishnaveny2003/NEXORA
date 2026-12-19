"""Tests for /sales and /sales/info endpoints."""

from unittest.mock import patch
from uuid import UUID, uuid4

import httpx

from models import orm
from models.orm import SaleStatus


def _make_product(db, name="Gadget", sku="GDG-001", price=10.0, final_product_id=None):
    p = orm.Product(product_name=name, sku=sku, final_product_id=final_product_id)
    db.add(p)
    db.flush()
    if price is not None:
        db.add(orm.ProductPrice(product_id=p.product_id, price=price, currency="USD"))
    db.commit()
    db.refresh(p)
    return p


def _make_sale(db, product_id, qty=2.0, price=10.0, total=None, status=SaleStatus.recorded):
    sale = orm.SaleOperation(
        product_id=product_id,
        quantity=qty,
        price=price,
        total_price=total if total is not None else qty * price,
        status=status,
    )
    db.add(sale)
    db.commit()
    db.refresh(sale)
    return sale


# ---------------------------------------------------------------------------
# GET /sales
# ---------------------------------------------------------------------------

def test_list_sales_empty(client, sales_headers):
    r = client.get("/api/v1/sales", headers=sales_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["items"] == []
    assert body["total"] == 0


def test_list_sales_returns_rows(client, db_session, sales_headers):
    p = _make_product(db_session)
    _make_sale(db_session, p.product_id)
    r = client.get("/api/v1/sales", headers=sales_headers)
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 1
    assert body["total"] == 1
    assert body["items"][0]["status"] == "recorded"
    assert body["items"][0]["sku"] == "GDG-001"


def test_list_sales_requires_auth(client):
    r = client.get("/api/v1/sales")
    assert r.status_code == 401


def test_list_sales_wrong_dept_forbidden(client, production_headers):
    r = client.get("/api/v1/sales", headers=production_headers)
    assert r.status_code == 403


# ---------------------------------------------------------------------------
# POST /sales
# ---------------------------------------------------------------------------

def test_create_sale(client, db_session, sales_headers):
    p = _make_product(db_session)
    payload = {"product_id": str(p.product_id), "quantity": 3.0, "price": 10.0}
    r = client.post("/api/v1/sales", json=payload, headers=sales_headers)
    assert r.status_code == 201
    body = r.json()
    assert body["quantity"] == 3.0
    assert body["total_price"] == 30.0
    assert body["product_name"] == "Gadget"
    assert body["status"] == "recorded"


def test_create_sale_with_final_product_consumes(client, db_session, sales_headers):
    fp_id = uuid4()
    p = _make_product(db_session, final_product_id=fp_id)
    payload = {"product_id": str(p.product_id), "quantity": 2.0, "price": 10.0}
    with patch("api.sales.consume_final_product", return_value={"new_quantity": 1.0}) as mock_consume:
        r = client.post("/api/v1/sales", json=payload, headers=sales_headers)
    assert r.status_code == 201
    mock_consume.assert_called_once()
    assert mock_consume.call_args.kwargs["final_product_id"] == fp_id
    assert mock_consume.call_args.kwargs["quantity"] == 2.0
    assert mock_consume.call_args.kwargs["reference_id"] == UUID(r.json()["operation_id"])


def test_create_sale_consume_failure_returns_409(client, db_session, sales_headers):
    fp_id = uuid4()
    p = _make_product(db_session, final_product_id=fp_id)
    payload = {"product_id": str(p.product_id), "quantity": 2.0, "price": 10.0}
    response = httpx.Response(409, json={"detail": "Insufficient quantity"}, request=httpx.Request("POST", "http://x"))
    err = httpx.HTTPStatusError("conflict", request=response.request, response=response)
    with patch("api.sales.consume_final_product", side_effect=err):
        r = client.post("/api/v1/sales", json=payload, headers=sales_headers)
    assert r.status_code == 409
    assert db_session.query(orm.SaleOperation).count() == 0


def test_create_sale_explicit_total_price(client, db_session, sales_headers):
    p = _make_product(db_session)
    payload = {"product_id": str(p.product_id), "quantity": 2.0, "price": 10.0, "total_price": 25.0}
    r = client.post("/api/v1/sales", json=payload, headers=sales_headers)
    assert r.status_code == 201
    assert r.json()["total_price"] == 25.0


def test_create_sale_unknown_product_rejected(client, sales_headers):
    payload = {"product_id": str(uuid4()), "quantity": 1.0, "price": 5.0}
    r = client.post("/api/v1/sales", json=payload, headers=sales_headers)
    assert r.status_code == 400


def test_create_sale_zero_quantity_rejected(client, db_session, sales_headers):
    p = _make_product(db_session)
    payload = {"product_id": str(p.product_id), "quantity": 0.0, "price": 5.0}
    r = client.post("/api/v1/sales", json=payload, headers=sales_headers)
    assert r.status_code == 422


def test_create_sale_requires_auth(client):
    r = client.post("/api/v1/sales", json={"product_id": str(uuid4()), "quantity": 1.0, "price": 5.0})
    assert r.status_code == 401


def test_create_sale_persists_to_db(client, db_session, sales_headers):
    p = _make_product(db_session)
    payload = {"product_id": str(p.product_id), "quantity": 1.0, "price": 7.0}
    r = client.post("/api/v1/sales", json=payload, headers=sales_headers)
    assert r.status_code == 201
    rows = db_session.query(orm.SaleOperation).all()
    assert len(rows) == 1
    assert rows[0].total_price == 7.0
    assert rows[0].status == SaleStatus.recorded


# ---------------------------------------------------------------------------
# POST /sales/{id}/void
# ---------------------------------------------------------------------------

def test_void_sale(client, db_session, sales_headers):
    p = _make_product(db_session)
    s = _make_sale(db_session, p.product_id)
    r = client.post(f"/api/v1/sales/{s.operation_id}/void", headers=sales_headers)
    assert r.status_code == 200
    assert r.json()["status"] == "voided"
    db_session.refresh(s)
    assert s.status == SaleStatus.voided


def test_void_sale_restores_final_product(client, db_session, sales_headers):
    fp_id = uuid4()
    p = _make_product(db_session, final_product_id=fp_id)
    s = _make_sale(db_session, p.product_id, qty=3.0)
    with patch("api.sales.restore_final_product", return_value={"new_quantity": 5.0}) as mock_restore:
        r = client.post(f"/api/v1/sales/{s.operation_id}/void", headers=sales_headers)
    assert r.status_code == 200
    mock_restore.assert_called_once_with(final_product_id=fp_id, quantity=3.0)


def test_void_sale_already_voided_rejected(client, db_session, sales_headers):
    p = _make_product(db_session)
    s = _make_sale(db_session, p.product_id, status=SaleStatus.voided)
    r = client.post(f"/api/v1/sales/{s.operation_id}/void", headers=sales_headers)
    assert r.status_code == 400


# ---------------------------------------------------------------------------
# PUT /sales/{id}
# ---------------------------------------------------------------------------

def test_update_sale_quantity(client, db_session, sales_headers):
    p = _make_product(db_session)
    s = _make_sale(db_session, p.product_id)
    r = client.put(f"/api/v1/sales/{s.operation_id}", json={"quantity": 5.0}, headers=sales_headers)
    assert r.status_code == 200
    assert r.json()["quantity"] == 5.0
    assert r.json()["total_price"] == 50.0


def test_update_voided_sale_rejected(client, db_session, sales_headers):
    p = _make_product(db_session)
    s = _make_sale(db_session, p.product_id, status=SaleStatus.voided)
    r = client.put(f"/api/v1/sales/{s.operation_id}", json={"quantity": 1.0}, headers=sales_headers)
    assert r.status_code == 400


def test_update_sale_empty_body_rejected(client, db_session, sales_headers):
    p = _make_product(db_session)
    s = _make_sale(db_session, p.product_id)
    r = client.put(f"/api/v1/sales/{s.operation_id}", json={}, headers=sales_headers)
    assert r.status_code == 422


def test_update_sale_not_found(client, sales_headers):
    r = client.put(f"/api/v1/sales/{uuid4()}", json={"quantity": 1.0}, headers=sales_headers)
    assert r.status_code == 404


def test_update_sale_product_id(client, db_session, sales_headers):
    p1 = _make_product(db_session, "Prod1", "P1")
    p2 = _make_product(db_session, "Prod2", "P2")
    s = _make_sale(db_session, p1.product_id)
    r = client.put(f"/api/v1/sales/{s.operation_id}", json={"product_id": str(p2.product_id)}, headers=sales_headers)
    assert r.status_code == 200
    assert r.json()["product_id"] == str(p2.product_id)


# ---------------------------------------------------------------------------
# DELETE /sales/{id}
# ---------------------------------------------------------------------------

def test_delete_recorded_sale_rejected(client, db_session, sales_headers):
    p = _make_product(db_session)
    s = _make_sale(db_session, p.product_id)
    r = client.delete(f"/api/v1/sales/{s.operation_id}", headers=sales_headers)
    assert r.status_code == 409
    assert db_session.query(orm.SaleOperation).count() == 1


def test_delete_voided_sale(client, db_session, sales_headers):
    p = _make_product(db_session)
    s = _make_sale(db_session, p.product_id, status=SaleStatus.voided)
    r = client.delete(f"/api/v1/sales/{s.operation_id}", headers=sales_headers)
    assert r.status_code == 204
    assert db_session.query(orm.SaleOperation).count() == 0


def test_delete_sale_not_found(client, sales_headers):
    r = client.delete(f"/api/v1/sales/{uuid4()}", headers=sales_headers)
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# GET /sales/info
# ---------------------------------------------------------------------------

def test_sales_info_empty(client, sales_headers):
    r = client.get("/api/v1/sales/info", headers=sales_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["total_sales_amount"] == 0.0
    assert body["total_quantity_sold"] == 0.0
    assert body["sale_count"] == 0
    assert body["products"] == []


def test_sales_info_aggregates_correctly(client, db_session, sales_headers):
    p = _make_product(db_session, price=10.0)
    _make_sale(db_session, p.product_id, qty=3.0, price=10.0)
    _make_sale(db_session, p.product_id, qty=2.0, price=10.0)
    r = client.get("/api/v1/sales/info", headers=sales_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["total_quantity_sold"] == 5.0
    assert body["total_sales_amount"] == 50.0
    assert body["sale_count"] == 2
    assert len(body["products"]) == 1
    breakdown = body["products"][0]
    assert breakdown["product_id"] == str(p.product_id)
    assert breakdown["sku"] == "GDG-001"
    assert breakdown["quantity_sold"] == 5.0
    assert breakdown["sale_count"] == 2


def test_sales_info_excludes_voided(client, db_session, sales_headers):
    p = _make_product(db_session, price=10.0)
    _make_sale(db_session, p.product_id, qty=3.0, price=10.0)
    _make_sale(db_session, p.product_id, qty=2.0, price=10.0, status=SaleStatus.voided)
    r = client.get("/api/v1/sales/info", headers=sales_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["sale_count"] == 1
    assert body["total_quantity_sold"] == 3.0


def test_sales_info_includes_products_with_no_sales(client, db_session, sales_headers):
    _make_product(db_session, "Unsold", "UNS-001")
    r = client.get("/api/v1/sales/info", headers=sales_headers)
    assert r.status_code == 200
    assert len(r.json()["products"]) == 1
    assert r.json()["products"][0]["quantity_sold"] == 0.0


def test_sales_info_requires_auth(client):
    r = client.get("/api/v1/sales/info")
    assert r.status_code == 401
