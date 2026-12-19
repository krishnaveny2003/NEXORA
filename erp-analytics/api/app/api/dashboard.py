from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.app.analytics import dashboard_kpis
from api.app.db.session import get_db
from api.app.schemas.dashboard import DashboardOverview

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview", response_model=DashboardOverview)
def overview(db: Session = Depends(get_db)) -> dict:
    return dashboard_kpis.dashboard_overview(db)
