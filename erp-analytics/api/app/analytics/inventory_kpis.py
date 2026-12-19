from sqlalchemy import text
from sqlalchemy.orm import Session

from api.app.db.queries import NO_DATA_HINT, analytics_data_available, latest_pipeline_run_id


def inventory_summary(db: Session) -> dict:
    if not analytics_data_available(db):
        return {
            "pipeline_run_id": None,
            "has_data": False,
            "message": NO_DATA_HINT,
            "stock_lot_count": 0,
            "total_quantity": 0.0,
            "pending_notifications": 0,
        }
    stock = db.execute(
        text(
            """
            SELECT COUNT(*) AS cnt, COALESCE(SUM(quantity), 0) AS qty
            FROM mart.inventory_enriched
            """
        )
    ).mappings().one()
    pending = db.execute(
        text(
            """
            SELECT COUNT(*) FROM mart.inventory_notifications_enriched
            WHERE notification_status = 'pending_validation'
            """
        )
    ).scalar()
    cnt = int(stock["cnt"])
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": cnt > 0,
        "message": None,
        "stock_lot_count": cnt,
        "total_quantity": float(stock["qty"]),
        "pending_notifications": int(pending or 0),
    }
