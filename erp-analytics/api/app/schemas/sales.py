from pydantic import BaseModel


class SalesSummary(BaseModel):
    pipeline_run_id: str | None
    has_data: bool = True
    message: str | None = None
    total_revenue: float
    sale_count: int
    total_quantity: float
    avg_order_value: float


class SalesByProduct(BaseModel):
    product_id: str | None
    product_name: str | None
    sale_count: int
    revenue: float
    quantity_sold: float
