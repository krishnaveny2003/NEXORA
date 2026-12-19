"""RBAC: production department access and admin bypass."""

from unittest.mock import patch
from uuid import uuid4


def test_get_all_final_products_without_token_returns_401(client):
    """Missing Authorization header is rejected."""
    response = client.get("/api/v1/final-products")
    assert response.status_code == 401


def test_get_all_final_products_production_allowed(client, production_headers):
    """Production department may list final products."""
    response = client.get("/api/v1/final-products", headers=production_headers)
    assert response.status_code == 200
    assert response.json()["items"] == []


def test_get_all_final_products_sales_forbidden(client, sales_headers):
    """Sales department cannot access production endpoints."""
    response = client.get("/api/v1/final-products", headers=sales_headers)
    assert response.status_code == 403
    assert response.json()["detail"] == "Production department required"


def test_get_all_intermediary_admin_allowed(client, admin_headers):
    """Admin may access production endpoints from any department."""
    response = client.get("/api/v1/intermediary-products", headers=admin_headers)
    assert response.status_code == 200


def test_get_all_waste_production_allowed(client, production_headers):
    """Production department may list waste."""
    response = client.get("/api/v1/waste", headers=production_headers)
    assert response.status_code == 200


def test_create_intermediary_production_allowed(client, production_headers):
    """Production department may create intermediary products."""
    with patch("api.intermediary.consume_inventory", return_value={"new_quantity": 2.0}):
        response = client.post(
            "/api/v1/intermediary-products",
            headers=production_headers,
            json={
                "raw_material_id": str(uuid4()),
                "inventory_id": str(uuid4()),
                "inventory_quantity": 10,
                "intermediary_product_quantity": 8,
                "unit_cost": 1.0,
                "total_cost": 8.0,
            },
        )
    assert response.status_code == 201
