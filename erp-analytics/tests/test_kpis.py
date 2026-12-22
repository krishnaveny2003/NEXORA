from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import mongomock
import pytest
from fastapi.testclient import TestClient
from jose import jwt

from api.app.analytics import reporting_kpis, sales_kpis
from api.app.config import get_settings
from api.app.db.session import MongoAnalyticsSession
from api.app.db.session import get_db
from api.app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def configure_auth(monkeypatch):
    app.dependency_overrides.clear()
    monkeypatch.setenv("AUTH_JWT_SECRET", "analytics-test-secret")
    monkeypatch.setenv("AUTH_JWT_ALGORITHM", "HS256")
    get_settings.cache_clear()
    client.headers.update(_auth_headers("admin", "admin"))
    yield
    client.headers.pop("Authorization", None)
    app.dependency_overrides.clear()
    get_settings.cache_clear()


def _auth_headers(department: str, role: str) -> dict[str, str]:
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "department": department,
            "role": role,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    return {"Authorization": f"Bearer {token}"}


def _mock_db(data_available: bool = False) -> MagicMock:
    """Build a Mongo analytics-session mock."""
    db = MagicMock()
    collection = MagicMock()
    collection.find_one.return_value = {"_id": "exists"} if data_available else None
    collection.count_documents.return_value = int(data_available)
    db.collection.return_value = collection
    db.documents.return_value = []
    return db


# ---------------------------------------------------------------------------
# Existing tests
# ---------------------------------------------------------------------------

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analytics_endpoint_requires_authentication():
    response = TestClient(app).get("/api/v1/sales/summary")

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("department", "role"),
    [("inventory", "manager"), ("sales", "employee")],
)
def test_sales_analytics_rejects_non_sales_managers(department, role):
    response = client.get(
        "/api/v1/sales/summary",
        headers=_auth_headers(department, role),
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    ("department", "path"),
    [
        ("sales", "/api/v1/sales/summary"),
        ("purchasing", "/api/v1/purchase/summary"),
        ("inventory", "/api/v1/inventory/summary"),
        ("production", "/api/v1/production/summary"),
    ],
)
def test_department_managers_can_read_their_analytics(department, path):
    app.dependency_overrides[get_db] = lambda: _mock_db()

    response = client.get(path, headers=_auth_headers(department, "manager"))

    assert response.status_code == 200


def test_department_manager_cannot_read_system_overview():
    response = client.get(
        "/api/v1/dashboard/overview",
        headers=_auth_headers("sales", "manager"),
    )

    assert response.status_code == 403


def test_sales_manager_cannot_read_purchase_reports():
    response = client.get(
        "/api/v1/reports/purchase/spend-trend",
        headers=_auth_headers("sales", "manager"),
    )

    assert response.status_code == 403


def test_admin_can_read_user_summary():
    db = _mock_db()
    db.documents.return_value = [
        {"department": "sales", "role": "manager"},
        {"department": "sales", "role": "employee"},
        {"department": "hr", "role": "employee"},
    ]
    app.dependency_overrides[get_db] = lambda: db

    response = client.get(
        "/api/v1/auth/summary",
        headers=_auth_headers("admin", "admin"),
    )

    assert response.status_code == 200
    assert response.json()["user_count"] == 3
    assert {row["role"]: row["user_count"] for row in response.json()["by_role"]} == {
        "manager": 1,
        "employee": 2,
    }


def test_sales_kpis_read_source_documents_from_mongodb():
    settings = get_settings()
    client = mongomock.MongoClient()
    database = client[settings.sales_database]
    database["sales"].insert_many([
        {
            "operation_id": "sale-1",
            "product_id": "product-1",
            "operation_date": "2026-01-03T00:00:00+00:00",
            "quantity": 2,
            "total_price": 12.5,
            "status": "recorded",
        },
        {
            "operation_id": "sale-2",
            "product_id": "product-1",
            "operation_date": "2026-01-04T00:00:00+00:00",
            "quantity": 1,
            "total_price": 8,
            "status": "recorded",
        },
    ])
    database["products"].insert_one({"product_id": "product-1", "product_name": "Tea"})
    db = MongoAnalyticsSession(client=client)
    try:
        summary = sales_kpis.sales_summary(db)
        trend = reporting_kpis.sales_revenue_trend(db, "day")
        top = reporting_kpis.sales_top_products(db, 5)
        assert summary["sale_count"] == 2
        assert summary["total_revenue"] == 20.5
        assert [point["value"] for point in trend["points"]] == [12.5, 8.0]
        assert top["points"][0]["label"] == "Tea"
        assert top["points"][0]["value"] == 20.5
    finally:
        client.close()


def test_production_efficiency_aggregates_production_and_waste_documents():
    settings = get_settings()
    client = mongomock.MongoClient()
    database = client[settings.production_database]
    database["intermediary_products"].insert_one({
        "production_date": "2026-01-03T00:00:00+00:00",
        "inventory_quantity": 10,
        "intermediary_product_quantity": 8,
        "total_cost": 20,
    })
    database["final_products"].insert_one({
        "production_date": "2026-01-04T00:00:00+00:00",
        "inventory_quantity": 10,
        "final_product_quantity": 5,
        "total_cost": 30,
    })
    database["waste"].insert_one({"price": 2})
    db = MongoAnalyticsSession(client=client)
    try:
        report = reporting_kpis.production_efficiency(db, "month")
        assert report["kpis"]["production_cost"] == 50
        assert report["kpis"]["waste_cost"] == 2
        assert report["kpis"]["yield_pct"] == 65
        assert report["points"][0]["output_qty"] == 13
    finally:
        client.close()


def test_inventory_coverage_uses_recent_inventory_movements():
    settings = get_settings()
    client = mongomock.MongoClient()
    database = client[settings.inventory_database]
    inventory_id = "lot-1"
    database["inventory"].insert_one({
        "id": inventory_id,
        "raw_material_id": "material-1",
        "quantity": 200,
        "status": "released",
    })
    database["inventory_history"].insert_one({
        "inventory_id": inventory_id,
        "exit_quantity": 100,
        "occurred_at": datetime.now(timezone.utc) - timedelta(days=1),
    })
    db = MongoAnalyticsSession(client=client)
    try:
        report = reporting_kpis.inventory_coverage(db)
        assert report["avg_days_cover"] == 60
        assert report["median_days_cover"] == 60
        assert report["materials_tracked"] == 1
    finally:
        client.close()


def test_dashboard_overview_with_mock_db():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/dashboard/overview")
        assert response.status_code == 200
        body = response.json()
        assert "sales" in body
        assert "purchase" in body
        assert "has_data" in body["purchase"]
    finally:
        app.dependency_overrides.clear()


def test_reports_sales_revenue_trend_with_mock_db():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/sales/revenue-trend")
        assert response.status_code == 200
        body = response.json()
        assert body["has_data"] is False
        assert body["granularity"] == "month"
        assert body["points"] == []
        assert body["message"]
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Supply chain endpoints
# ---------------------------------------------------------------------------

def test_supply_chain_list_shape():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/supply-chain")
        assert response.status_code == 200
        body = response.json()
        assert "items" in body
        assert "has_data" in body
        assert isinstance(body["items"], list)
    finally:
        app.dependency_overrides.clear()


def test_supply_chain_list_limit_param():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/supply-chain?limit=10")
        assert response.status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_supply_chain_list_limit_out_of_range():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/supply-chain?limit=999")
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_supply_chain_trace_shape():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/supply-chain/some-op-id")
        assert response.status_code == 200
        body = response.json()
        assert "chain" in body
        assert "has_data" in body
        assert "purchase_operation_id" in body
        assert body["purchase_operation_id"] == "some-op-id"
    finally:
        app.dependency_overrides.clear()


def test_supply_chain_trace_no_data_returns_empty_chain():
    def override_db():
        yield _mock_db(data_available=False)

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/supply-chain/op-xyz")
        assert response.status_code == 200
        body = response.json()
        assert body["has_data"] is False
        assert body["chain"] == []
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Reorder alerts endpoint
# ---------------------------------------------------------------------------

def test_reorder_alerts_shape():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/inventory/reorder-alerts")
        assert response.status_code == 200
        body = response.json()
        assert "alerts" in body
        assert "critical_count" in body
        assert "warning_count" in body
        assert isinstance(body["alerts"], list)
        assert isinstance(body["critical_count"], int)
        assert isinstance(body["warning_count"], int)
    finally:
        app.dependency_overrides.clear()


def test_reorder_alerts_filter_param_accepted():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        for level in ("critical", "warning", "ok", "no_consumption_data"):
            response = client.get(f"/api/v1/reports/inventory/reorder-alerts?alert_level={level}")
            assert response.status_code == 200, f"Failed for alert_level={level}"
    finally:
        app.dependency_overrides.clear()


def test_reorder_alerts_no_data_returns_zeros():
    def override_db():
        yield _mock_db(data_available=False)

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/inventory/reorder-alerts")
        assert response.status_code == 200
        body = response.json()
        assert body["critical_count"] == 0
        assert body["warning_count"] == 0
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Cost drift endpoint
# ---------------------------------------------------------------------------

def test_cost_drift_shape():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/purchase/cost-drift")
        assert response.status_code == 200
        body = response.json()
        assert "drifted" in body
        assert "has_data" in body
        assert "threshold_pct" in body
        assert body["threshold_pct"] == 10.0
    finally:
        app.dependency_overrides.clear()


def test_cost_drift_custom_threshold():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/purchase/cost-drift?threshold_pct=5.0")
        assert response.status_code == 200
        body = response.json()
        assert body["threshold_pct"] == 5.0
        assert isinstance(body["drifted"], list)
    finally:
        app.dependency_overrides.clear()


def test_cost_drift_threshold_out_of_range():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/purchase/cost-drift?threshold_pct=0.0")
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Existing report endpoints smoke tests
# ---------------------------------------------------------------------------

def test_purchase_spend_trend_shape():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/purchase/spend-trend")
        assert response.status_code == 200
        body = response.json()
        assert "points" in body
        assert "granularity" in body
    finally:
        app.dependency_overrides.clear()


def test_inventory_by_status_shape():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/inventory/by-status")
        assert response.status_code == 200
        assert "points" in response.json()
    finally:
        app.dependency_overrides.clear()


def test_sales_summary_core_fields():
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/sales/summary")
        assert response.status_code == 200
        body = response.json()
        assert "total_revenue" in body
        assert "sale_count" in body
        assert "streaming_last_24h" not in body
        assert "has_streaming" not in body
    finally:
        app.dependency_overrides.clear()


def test_granularity_invalid_rejected_by_api():
    """FastAPI's Literal type validation rejects unknown granularity values with 422."""
    def override_db():
        yield _mock_db()

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/reports/sales/revenue-trend?granularity=year")
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()
