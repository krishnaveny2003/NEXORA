from api.app.db.queries import NO_DATA_HINT, latest_pipeline_run_id
from api.app.db.session import MongoAnalyticsSession


def inventory_summary(db: MongoAnalyticsSession) -> dict:
    stock = db.documents("inventory", "inventory")
    pending = [
        row for row in db.documents("inventory", "inventory_notifications")
        if row.get("status") == "pending_validation"
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db) if stock else None,
        "has_data": bool(stock),
        "message": None if stock else NO_DATA_HINT,
        "stock_lot_count": len(stock),
        "total_quantity": sum(float(row.get("quantity") or 0) for row in stock),
        "pending_notifications": len(pending),
    }
