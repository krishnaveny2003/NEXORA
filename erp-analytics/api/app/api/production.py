from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.app.analytics import production_kpis
from api.app.db.session import get_db

router = APIRouter(prefix="/production", tags=["production"])


@router.get("/summary")
def summary(db: Session = Depends(get_db)) -> dict:
    return production_kpis.production_summary(db)
