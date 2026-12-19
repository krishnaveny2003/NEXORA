from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.app.analytics import inventory_kpis
from api.app.db.session import get_db
from api.app.schemas.inventory import InventorySummary

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.get("/summary", response_model=InventorySummary)
def summary(db: Session = Depends(get_db)) -> dict:
    return inventory_kpis.inventory_summary(db)
