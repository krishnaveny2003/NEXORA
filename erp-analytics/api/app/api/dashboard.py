from fastapi import APIRouter, Depends

from api.app.analytics import dashboard_kpis
from api.app.db.session import MongoAnalyticsSession, get_db
from api.app.schemas.dashboard import DashboardOverview

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview", response_model=DashboardOverview)
def overview(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return dashboard_kpis.dashboard_overview(db)
