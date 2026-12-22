from fastapi import APIRouter, Depends

from api.app.analytics import purchase_kpis
from api.app.db.session import MongoAnalyticsSession, get_db
from api.app.schemas.purchase import PurchaseByStatus, PurchaseSummary

router = APIRouter(prefix="/purchase", tags=["purchase"])


@router.get("/summary", response_model=PurchaseSummary)
def summary(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return purchase_kpis.purchase_summary(db)


@router.get("/by-status", response_model=list[PurchaseByStatus])
def by_status(db: MongoAnalyticsSession = Depends(get_db)) -> list[dict]:
    return purchase_kpis.purchase_by_status(db)
