from sqlalchemy import text
from sqlalchemy.orm import Session

from api.app.db.queries import NO_DATA_HINT, analytics_data_available, latest_pipeline_run_id


def purchase_summary(db: Session) -> dict:
    if not analytics_data_available(db):
        return {
            "has_data": False,
            "message": NO_DATA_HINT,
            "pipeline_run_id": None,
            "operation_count": 0,
            "total_spend": 0.0,
            "avg_unit_price": 0.0,
        }
    row = db.execute(
        text(
            """
            SELECT
                COUNT(*) AS operation_count,
                COALESCE(SUM(line_total), 0) AS total_spend,
                COALESCE(AVG(unit_price), 0) AS avg_unit_price
            FROM mart.purchasing_enriched
            """
        )
    ).mappings().one()
    operation_count = int(row["operation_count"])
    return {
        "has_data": operation_count > 0,
        "message": None,
        "pipeline_run_id": latest_pipeline_run_id(db),
        "operation_count": operation_count,
        "total_spend": float(row["total_spend"]),
        "avg_unit_price": float(row["avg_unit_price"]),
    }


def purchase_by_status(db: Session) -> list[dict]:
    if not analytics_data_available(db):
        return []
    rows = db.execute(
        text(
            """
            SELECT status, COUNT(*) AS count, COALESCE(SUM(line_total), 0) AS amount
            FROM mart.purchasing_enriched
            GROUP BY status
            ORDER BY count DESC
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]
