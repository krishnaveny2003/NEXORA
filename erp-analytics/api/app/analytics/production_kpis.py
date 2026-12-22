from api.app.db.queries import latest_pipeline_run_id
from api.app.db.session import MongoAnalyticsSession


def production_summary(db: MongoAnalyticsSession) -> dict:
    intermediary = db.documents("production", "intermediary_products")
    final = db.documents("production", "final_products")
    waste = db.documents("production", "waste")
    return {
        "pipeline_run_id": latest_pipeline_run_id(db) if intermediary or final or waste else None,
        "intermediary_count": len(intermediary),
        "final_count": len(final),
        "waste_cost": sum(float(row.get("price") or 0) for row in waste),
        "total_production_cost": sum(
            float(row.get("total_cost") or 0) for row in intermediary + final
        ),
    }
