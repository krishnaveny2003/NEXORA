from api.app.db.queries import NO_DATA_HINT, latest_pipeline_run_id
from api.app.db.session import MongoAnalyticsSession


def _purchases(db: MongoAnalyticsSession) -> list[dict]:
    return db.documents("purchase", "purchasing")


def purchase_summary(db: MongoAnalyticsSession) -> dict:
    rows = _purchases(db)
    if not rows:
        return {
            "has_data": False,
            "message": NO_DATA_HINT,
            "pipeline_run_id": None,
            "operation_count": 0,
            "total_spend": 0.0,
            "avg_unit_price": 0.0,
        }
    spend = sum(float(row.get("quantity") or 0) * float(row.get("unit_price") or 0) for row in rows)
    avg_price = sum(float(row.get("unit_price") or 0) for row in rows) / len(rows)
    return {
        "has_data": True,
        "message": None,
        "pipeline_run_id": latest_pipeline_run_id(db),
        "operation_count": len(rows),
        "total_spend": spend,
        "avg_unit_price": avg_price,
    }


def purchase_by_status(db: MongoAnalyticsSession) -> list[dict]:
    grouped: dict[str, dict] = {}
    for row in _purchases(db):
        status = row.get("status", "unknown")
        item = grouped.setdefault(status, {"status": status, "count": 0, "amount": 0.0})
        item["count"] += 1
        item["amount"] += float(row.get("quantity") or 0) * float(row.get("unit_price") or 0)
    return sorted(grouped.values(), key=lambda row: row["count"], reverse=True)
