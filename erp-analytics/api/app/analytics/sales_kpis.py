from sqlalchemy import text
from sqlalchemy.orm import Session

from api.app.db.queries import NO_DATA_HINT, analytics_data_available, latest_pipeline_run_id


def sales_summary(db: Session) -> dict:
    if not analytics_data_available(db):
        return {
            "pipeline_run_id": None,
            "has_data": False,
            "message": NO_DATA_HINT,
            "total_revenue": 0.0,
            "sale_count": 0,
            "total_quantity": 0.0,
            "avg_order_value": 0.0,
        }
    row = db.execute(
        text(
            """
            SELECT
                COUNT(*) AS sale_count,
                COALESCE(SUM(total_price), 0) AS total_revenue,
                COALESCE(SUM(quantity), 0) AS total_quantity
            FROM mart.sales_enriched
            """
        )
    ).mappings().one()
    sale_count = int(row["sale_count"])
    total_revenue = float(row["total_revenue"])
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": sale_count > 0,
        "message": None,
        "total_revenue": total_revenue,
        "sale_count": sale_count,
        "total_quantity": float(row["total_quantity"]),
        "avg_order_value": total_revenue / sale_count if sale_count else 0.0,
    }


def sales_by_product(db: Session) -> list[dict]:
    if not analytics_data_available(db):
        return []
    rows = db.execute(
        text(
            """
            SELECT
                product_id,
                product_name,
                COUNT(*) AS sale_count,
                COALESCE(SUM(total_price), 0) AS revenue,
                COALESCE(SUM(quantity), 0) AS quantity_sold
            FROM mart.sales_enriched
            GROUP BY product_id, product_name
            ORDER BY revenue DESC
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]
