"""Sales service: Excel export and PDF invoice endpoints."""

from datetime import datetime, timezone
from uuid import uuid4


def _seed(db_session):
    """Insert one product, one price, and one sale; return their ids."""
    from models import orm

    product = orm.Product(product_name="Widget A", sku="WGT-A")
    db_session.add(product)
    db_session.flush()

    price = orm.ProductPrice(product_id=product.product_id, price=25.50, currency="DZD")
    db_session.add(price)
    db_session.flush()

    sale = orm.SaleOperation(
        product_id=product.product_id,
        quantity=4,
        price=25.50,
        total_price=102.0,
        operation_date=datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc),
    )
    db_session.add(sale)
    db_session.commit()
    db_session.refresh(sale)

    return {
        "product_id": product.product_id,
        "sale_id": sale.operation_id,
    }


def test_export_sales_returns_xlsx(client, sales_headers, db_session):
    ids = _seed(db_session)
    response = client.get("/api/v1/export/sales", headers=sales_headers)
    assert response.status_code == 200
    assert "spreadsheetml" in response.headers["content-type"]
    assert len(response.content) > 0


def test_export_sales_empty_returns_xlsx(client, sales_headers):
    response = client.get("/api/v1/export/sales", headers=sales_headers)
    assert response.status_code == 200
    assert "spreadsheetml" in response.headers["content-type"]


def test_export_products_returns_xlsx(client, sales_headers, db_session):
    _seed(db_session)
    response = client.get("/api/v1/export/products", headers=sales_headers)
    assert response.status_code == 200
    assert "spreadsheetml" in response.headers["content-type"]
    assert len(response.content) > 0


def test_export_sales_requires_auth(client):
    response = client.get("/api/v1/export/sales")
    assert response.status_code == 401


def test_export_sales_wrong_department_forbidden(client, production_headers):
    response = client.get("/api/v1/export/sales", headers=production_headers)
    assert response.status_code == 403


def test_export_sales_admin_allowed(client, admin_headers, db_session):
    _seed(db_session)
    response = client.get("/api/v1/export/sales", headers=admin_headers)
    assert response.status_code == 200


def test_pdf_invoice_returns_pdf(client, sales_headers, db_session):
    ids = _seed(db_session)
    response = client.get(f"/api/v1/pdf/sales/{ids['sale_id']}", headers=sales_headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content[:4] == b"%PDF"


def test_pdf_invoice_not_found(client, sales_headers):
    response = client.get(f"/api/v1/pdf/sales/{uuid4()}", headers=sales_headers)
    assert response.status_code == 404


def test_pdf_invoice_requires_auth(client, db_session):
    ids = _seed(db_session)
    response = client.get(f"/api/v1/pdf/sales/{ids['sale_id']}")
    assert response.status_code == 401


def test_pdf_invoice_wrong_department_forbidden(client, production_headers, db_session):
    ids = _seed(db_session)
    response = client.get(f"/api/v1/pdf/sales/{ids['sale_id']}", headers=production_headers)
    assert response.status_code == 403


def test_pdf_invoice_admin_allowed(client, admin_headers, db_session):
    ids = _seed(db_session)
    response = client.get(f"/api/v1/pdf/sales/{ids['sale_id']}", headers=admin_headers)
    assert response.status_code == 200
    assert response.content[:4] == b"%PDF"
