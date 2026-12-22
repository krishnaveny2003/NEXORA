"""Tests for /products endpoints."""

from uuid import uuid4

from models import orm


def _make_product(db, name="Widget A", sku="WGT-A", price=None, final_product_id=None):
    p = orm.Product(product_name=name, sku=sku, final_product_id=final_product_id)
    db.add(p)
    db.flush()
    if price is not None:
        db.add(orm.ProductPrice(product_id=p.product_id, price=price, currency="USD"))
    db.commit()
    db.refresh(p)
    return p


# ---------------------------------------------------------------------------
# GET /products
# ---------------------------------------------------------------------------

def test_list_products_empty(client, sales_headers):
    r = client.get("/api/v1/products", headers=sales_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["items"] == []
    assert body["total"] == 0
    assert body["skip"] == 0
    assert body["limit"] == 100


def test_list_products_returns_all(client, db_session, sales_headers):
    _make_product(db_session, "Alpha", "ALP")
    _make_product(db_session, "Beta", "BET")
    r = client.get("/api/v1/products", headers=sales_headers)
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 2
    assert body["total"] == 2


def test_list_products_requires_auth(client):
    r = client.get("/api/v1/products")
    assert r.status_code == 401


def test_list_products_wrong_dept_forbidden(client, production_headers):
    r = client.get("/api/v1/products", headers=production_headers)
    assert r.status_code == 403


# ---------------------------------------------------------------------------
# GET /products/{id}
# ---------------------------------------------------------------------------

def test_get_product_by_id(client, db_session, sales_headers):
    p = _make_product(db_session, price=9.99)
    r = client.get(f"/api/v1/products/{p.product_id}", headers=sales_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["product_id"] == str(p.product_id)
    assert body["sku"] == "WGT-A"
    assert body["latest_price"]["price"] == "9.99"
    assert "product_price_id" in body["latest_price"]
    assert "created_at" in body["latest_price"]


def test_get_product_by_id_not_found(client, sales_headers):
    r = client.get(f"/api/v1/products/{uuid4()}", headers=sales_headers)
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# POST /products
# ---------------------------------------------------------------------------

def test_create_product_minimal(client, sales_headers):
    payload = {"product_name": "New Gadget", "sku": "NGT-001"}
    r = client.post("/api/v1/products", json=payload, headers=sales_headers)
    assert r.status_code == 201
    body = r.json()
    assert body["product_name"] == "New Gadget"
    assert body["sku"] == "NGT-001"
    assert body["final_product_id"] is None
    assert body["latest_price"] is None


def test_create_product_with_final_product_id(client, sales_headers):
    fp_id = str(uuid4())
    payload = {"product_name": "Linked", "sku": "LNK-001", "final_product_id": fp_id}
    r = client.post("/api/v1/products", json=payload, headers=sales_headers)
    assert r.status_code == 201
    assert r.json()["final_product_id"] == fp_id


def test_create_product_with_price(client, sales_headers):
    payload = {"product_name": "Priced Item", "sku": "PRC-001", "price": "12.50", "currency": "USD"}
    r = client.post("/api/v1/products", json=payload, headers=sales_headers)
    assert r.status_code == 201
    assert r.json()["latest_price"]["price"] == "12.50"
    assert r.json()["latest_price"]["currency"] == "USD"


def test_create_product_price_without_currency_rejected(client, sales_headers):
    payload = {"product_name": "Bad Item", "sku": "BAD-001", "price": "5.00"}
    r = client.post("/api/v1/products", json=payload, headers=sales_headers)
    assert r.status_code == 422


def test_create_product_duplicate_name_rejected(client, db_session, sales_headers):
    _make_product(db_session, "Dup", "DUP-1")
    r = client.post("/api/v1/products", json={"product_name": "Dup", "sku": "DUP-2"}, headers=sales_headers)
    assert r.status_code == 409


def test_create_product_duplicate_sku_rejected(client, db_session, sales_headers):
    _make_product(db_session, "UniqueA", "SHARED-SKU")
    r = client.post("/api/v1/products", json={"product_name": "UniqueB", "sku": "SHARED-SKU"}, headers=sales_headers)
    assert r.status_code == 409


def test_create_product_requires_auth(client):
    r = client.post("/api/v1/products", json={"product_name": "X", "sku": "Y"})
    assert r.status_code == 401


def test_create_product_wrong_dept_forbidden(client, production_headers):
    r = client.post("/api/v1/products", json={"product_name": "X", "sku": "Y"}, headers=production_headers)
    assert r.status_code == 403


# ---------------------------------------------------------------------------
# PUT /products/{id}
# ---------------------------------------------------------------------------

def test_update_product_name(client, db_session, sales_headers):
    p = _make_product(db_session)
    r = client.put(f"/api/v1/products/{p.product_id}", json={"product_name": "Updated Name"}, headers=sales_headers)
    assert r.status_code == 200
    assert r.json()["product_name"] == "Updated Name"


def test_update_product_sku_and_final_product(client, db_session, sales_headers):
    p = _make_product(db_session)
    fp_id = str(uuid4())
    r = client.put(
        f"/api/v1/products/{p.product_id}",
        json={"sku": "NEW-SKU", "final_product_id": fp_id},
        headers=sales_headers,
    )
    assert r.status_code == 200
    assert r.json()["sku"] == "NEW-SKU"
    assert r.json()["final_product_id"] == fp_id


def test_update_product_adds_price(client, db_session, sales_headers):
    p = _make_product(db_session)
    r = client.put(f"/api/v1/products/{p.product_id}", json={"price": "25.00", "currency": "EUR"}, headers=sales_headers)
    assert r.status_code == 200
    assert r.json()["latest_price"]["price"] == "25.00"
    assert r.json()["latest_price"]["currency"] == "EUR"


def test_update_product_not_found(client, sales_headers):
    r = client.put(f"/api/v1/products/{uuid4()}", json={"product_name": "X"}, headers=sales_headers)
    assert r.status_code == 404


def test_update_product_empty_body_rejected(client, db_session, sales_headers):
    p = _make_product(db_session)
    r = client.put(f"/api/v1/products/{p.product_id}", json={}, headers=sales_headers)
    assert r.status_code == 422


# ---------------------------------------------------------------------------
# DELETE /products/{id}
# ---------------------------------------------------------------------------

def test_delete_product(client, db_session, sales_headers):
    p = _make_product(db_session)
    r = client.delete(f"/api/v1/products/{p.product_id}", headers=sales_headers)
    assert r.status_code == 204
    assert db_session.query(orm.Product).filter(orm.Product.is_active.is_(True)).count() == 0


def test_soft_delete_product_with_sales_preserves_history(client, db_session, sales_headers):
    p = _make_product(db_session, price=10.0)
    sale = orm.SaleOperation(
        product_id=p.product_id, quantity=1.0, price=10.0,
        total_price=10.0,
    )
    db_session.add(sale)
    db_session.commit()
    r = client.delete(f"/api/v1/products/{p.product_id}", headers=sales_headers)
    assert r.status_code == 204
    assert db_session.query(orm.Product).filter(orm.Product.is_active.is_(True)).count() == 0
    assert db_session.query(orm.SaleOperation).count() == 1


def test_delete_product_not_found(client, sales_headers):
    r = client.delete(f"/api/v1/products/{uuid4()}", headers=sales_headers)
    assert r.status_code == 404
