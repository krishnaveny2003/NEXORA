"""RBAC: sales department access and admin bypass."""


def test_get_all_products_without_token_returns_401(client):
    """Missing Authorization header is rejected."""
    response = client.get("/api/v1/products")
    assert response.status_code == 401


def test_get_all_products_sales_allowed(client, sales_headers):
    """Sales department may list products."""
    response = client.get("/api/v1/products", headers=sales_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 0


def test_get_all_products_production_forbidden(client, production_headers):
    """Production department cannot access sales endpoints."""
    response = client.get("/api/v1/products", headers=production_headers)
    assert response.status_code == 403
    assert response.json()["detail"] == "Sales department required"


def test_get_sales_info_admin_allowed(client, admin_headers):
    """Admin may access sales endpoints from any department."""
    response = client.get("/api/v1/sales/info", headers=admin_headers)
    assert response.status_code == 200


def test_get_all_sales_sales_allowed(client, sales_headers):
    """Sales department may list sales."""
    response = client.get("/api/v1/sales", headers=sales_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 0
