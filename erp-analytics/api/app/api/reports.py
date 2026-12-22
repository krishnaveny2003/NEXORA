from typing import Literal

from fastapi import APIRouter, Depends, Query

from api.app.analytics import reporting_kpis
from api.app.db.session import MongoAnalyticsSession, get_db
from api.app.schemas.reporting import (
    CategoryChartReport,
    DashboardTrendReport,
    MultiSeriesReport,
    TimeSeriesReport,
)

router = APIRouter(prefix="/reports", tags=["reports"])

GranularityQuery = Literal["day", "week", "month"]


@router.get("/sales/revenue-trend", response_model=TimeSeriesReport)
def sales_revenue_trend(
    granularity: GranularityQuery = Query("month", description="Time bucket: day, week, or month."),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.sales_revenue_trend(db, granularity)


@router.get("/sales/top-products", response_model=CategoryChartReport)
def sales_top_products(
    limit: int = Query(10, ge=1, le=50),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.sales_top_products(db, limit)


@router.get("/purchase/spend-trend", response_model=TimeSeriesReport)
def purchase_spend_trend(
    granularity: GranularityQuery = Query("month"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.purchase_spend_trend(db, granularity)


@router.get("/purchase/by-status", response_model=CategoryChartReport)
def purchase_by_status(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return reporting_kpis.purchase_by_status_chart(db)


@router.get("/purchase/top-providers", response_model=CategoryChartReport)
def purchase_top_providers(
    limit: int = Query(10, ge=1, le=50),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.purchase_top_providers(db, limit)


@router.get("/purchase/top-materials", response_model=CategoryChartReport)
def purchase_top_materials(
    limit: int = Query(10, ge=1, le=50),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.purchase_top_raw_materials(db, limit)


@router.get("/inventory/by-status", response_model=CategoryChartReport)
def inventory_by_status(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return reporting_kpis.inventory_by_status_chart(db)


@router.get("/inventory/stock-by-material", response_model=CategoryChartReport)
def inventory_stock_by_material(
    limit: int = Query(15, ge=1, le=50),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.inventory_stock_by_material(db, limit)


@router.get("/production/output-trend", response_model=MultiSeriesReport)
def production_output_trend(
    granularity: GranularityQuery = Query("month"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.production_output_trend(db, granularity)


@router.get("/production/cost-trend", response_model=TimeSeriesReport)
def production_cost_trend(
    granularity: GranularityQuery = Query("month"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.production_cost_trend(db, granularity)


@router.get("/dashboard/business-trend", response_model=DashboardTrendReport)
def dashboard_business_trend(
    granularity: GranularityQuery = Query("month"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.dashboard_business_trend(db, granularity)


@router.get("/supply-chain")
def supply_chain_list(
    limit: int = Query(50, ge=1, le=200),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.supply_chain_list(db, limit)


@router.get("/supply-chain/by-inventory/{inventory_id}")
def supply_chain_by_inventory(
    inventory_id: str,
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.supply_chain_by_inventory(db, inventory_id)


@router.get("/supply-chain/{purchase_operation_id}")
def supply_chain_trace(
    purchase_operation_id: str,
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.supply_chain_trace(db, purchase_operation_id)


@router.get("/inventory/reorder-alerts")
def inventory_reorder_alerts(
    alert_level: str | None = Query(None, description="Filter: critical, warning, ok, no_consumption_data"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.reorder_alerts(db, alert_level)


@router.get("/purchase/cost-drift")
def purchase_cost_drift(
    threshold_pct: float = Query(10.0, ge=0.1, le=100.0),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.cost_drift_report(db, threshold_pct)


@router.get("/dashboard/margin-trend")
def margin_pnl_trend(
    granularity: GranularityQuery = Query("month"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.margin_pnl_trend(db, granularity)


@router.get("/sales/growth")
def sales_growth(
    granularity: GranularityQuery = Query("month"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.sales_growth(db, granularity)


@router.get("/sales/aov-trend", response_model=TimeSeriesReport)
def sales_aov_trend(
    granularity: GranularityQuery = Query("month"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.sales_aov_trend(db, granularity)


@router.get("/sales/product-concentration")
def sales_product_concentration(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return reporting_kpis.sales_product_concentration(db)


@router.get("/purchase/growth")
def purchase_growth(
    granularity: GranularityQuery = Query("month"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.purchase_growth(db, granularity)


@router.get("/purchase/provider-concentration")
def purchase_provider_concentration(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return reporting_kpis.purchase_provider_concentration(db)


@router.get("/inventory/coverage")
def inventory_coverage(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return reporting_kpis.inventory_coverage(db)


@router.get("/inventory/fill-rate")
def inventory_fill_rate(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return reporting_kpis.inventory_fill_rate(db)


@router.get("/inventory/expiry-risk")
def inventory_expiry_risk(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return reporting_kpis.inventory_expiry_risk(db)


@router.get("/production/efficiency")
def production_efficiency(
    granularity: GranularityQuery = Query("month"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.production_efficiency(db, granularity)


@router.get("/dashboard/correlation")
def business_correlation(
    granularity: GranularityQuery = Query("month"),
    db: MongoAnalyticsSession = Depends(get_db),
) -> dict:
    return reporting_kpis.business_correlation(db, granularity)
