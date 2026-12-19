from pydantic import BaseModel, Field


class PurchaseSummary(BaseModel):
    has_data: bool = Field(description="False when the warehouse has no ETL data yet.")
    message: str | None = Field(
        default=None,
        description="Set when has_data is false; explains how to load analytics.",
    )
    pipeline_run_id: str | None
    operation_count: int
    total_spend: float
    avg_unit_price: float


class PurchaseByStatus(BaseModel):
    status: str | None
    count: int
    amount: float
