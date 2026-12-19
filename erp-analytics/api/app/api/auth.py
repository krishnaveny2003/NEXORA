from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.app.analytics import auth_kpis
from api.app.db.session import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/summary")
def summary(db: Session = Depends(get_db)) -> dict:
    return auth_kpis.auth_summary(db)
