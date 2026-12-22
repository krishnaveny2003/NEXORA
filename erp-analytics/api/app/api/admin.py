from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.app.db.session import MongoAnalyticsSession, get_db

router = APIRouter(prefix="/admin", tags=["admin"])


class DataFreshnessResponse(BaseModel):
    pipeline_run_id: str | None = None
    status: str | None = None
    finished_at: str | None = None
    minutes_since_last_run: float | None = None
    row_counts: dict | None = None


@router.get("/data-freshness", response_model=DataFreshnessResponse)
def data_freshness(db: MongoAnalyticsSession = Depends(get_db)) -> DataFreshnessResponse:
    latest = None
    sources = (
        ("auth", "users"),
        ("purchase", "purchasing"),
        ("purchase", "providers"),
        ("purchase", "raw_materials"),
        ("inventory", "inventory"),
        ("inventory", "inventory_notifications"),
        ("production", "intermediary_products"),
        ("production", "final_products"),
        ("production", "waste"),
        ("sales", "sales"),
        ("sales", "products"),
    )
    for domain, collection in sources:
        for field in ("updated_at", "created_at", "operation_date", "occurred_at"):
            document = db.collection(domain, collection).find_one(
                {field: {"$exists": True}}, {field: 1}, sort=[(field, -1)]
            )
            value = document.get(field) if document else None
            if isinstance(value, str):
                try:
                    value = datetime.fromisoformat(value.replace("Z", "+00:00"))
                except ValueError:
                    value = None
            if isinstance(value, datetime) and (latest is None or value > latest):
                latest = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
    if latest is None:
        return DataFreshnessResponse()
    minutes = round((datetime.now(timezone.utc) - latest).total_seconds() / 60, 1)
    return DataFreshnessResponse(
        status="live",
        finished_at=latest.isoformat(),
        minutes_since_last_run=max(0.0, minutes),
    )
