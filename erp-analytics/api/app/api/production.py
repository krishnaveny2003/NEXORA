from fastapi import APIRouter, Depends

from api.app.analytics import production_kpis
from api.app.db.session import MongoAnalyticsSession, get_db

router = APIRouter(prefix="/production", tags=["production"])


@router.get("/summary")
def summary(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return production_kpis.production_summary(db)
