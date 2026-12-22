from fastapi import APIRouter, Depends

from api.app.analytics import sales_kpis
from api.app.db.session import MongoAnalyticsSession, get_db
from api.app.schemas.sales import SalesByProduct, SalesSummary

router = APIRouter(prefix="/sales", tags=["sales"])


@router.get("/summary", response_model=SalesSummary)
def summary(db: MongoAnalyticsSession = Depends(get_db)) -> dict:
    return sales_kpis.sales_summary(db)


@router.get("/by-product", response_model=list[SalesByProduct])
def by_product(db: MongoAnalyticsSession = Depends(get_db)) -> list[dict]:
    return sales_kpis.sales_by_product(db)
