from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from api.app.db.session import get_db
from api.app.main import app

client = TestClient(app)


def _mock_db(data_available: bool = False) -> MagicMock:
    """
    Build a mock DB session.
    - data_available=False → analytics_data_available() returns False (no mart data)
    - data_available=True  → first() returns a truthy sentinel for the availability check
    """
    db = MagicMock()
    # analytics_data_available uses .execute(...).first()
    # latest_pipeline_run_id uses .execute(...).first() → row[0]
    sentinel = MagicMock()
    sentinel.__getitem__ = lambda self, key: None  # row[0] → None
    db.execute.return_value.first.return_value = sentinel if data_available else None
    db.execute.return_value.mappings.return_value.first.return_value = None
    db.execute.return_value.mappings.return_value.one.return_value = {
        "sale_count": 0,
        "total_revenue": 0.0,
        "total_quantity": 0.0,
        "operation_count": 0,
        "total_spend": 0.0,
        "avg_unit_price": 0.0,
        "cnt": 0,
        "qty": 0.0,
        "intermediary_count": 0,
        "final_count": 0,
        "waste_cost": 0.0,
        "total_production_cost": 0.0,
    }
    db.execute.return_value.mappings.return_value.all.return_value = []
    db.execute.return_value.scalar.return_value = 0
    return db


# ---------------------------------------------------------------------------
# Existing tests
# ---------------------------------------------------------------------------

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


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
# ETL freshness endpoint
# ---------------------------------------------------------------------------

def test_etl_last_run_shape():
    def override_db():
        db = _mock_db()
        db.execute.return_value.mappings.return_value.first.return_value = None
        yield db

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/admin/etl/last-run")
        assert response.status_code == 200
        body = response.json()
        assert "pipeline_run_id" in body
        assert "minutes_since_last_run" in body
        assert "status" in body
    finally:
        app.dependency_overrides.clear()


def test_etl_last_run_empty_returns_nulls():
    def override_db():
        db = _mock_db()
        db.execute.return_value.mappings.return_value.first.return_value = None
        yield db

    app.dependency_overrides[get_db] = override_db
    try:
        response = client.get("/api/v1/admin/etl/last-run")
        assert response.status_code == 200
        body = response.json()
        assert body["pipeline_run_id"] is None
        assert body["minutes_since_last_run"] is None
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
