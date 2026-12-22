from fastapi import APIRouter, Depends

from api.app.analytics import auth_kpis
from api.app.db.session import MongoAnalyticsSession, get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/summary")
def summary(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return auth_kpis.auth_summary(db)
