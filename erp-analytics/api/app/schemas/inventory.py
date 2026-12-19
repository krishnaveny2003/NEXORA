from pydantic import BaseModel


class InventorySummary(BaseModel):
    pipeline_run_id: str | None
    stock_lot_count: int
    total_quantity: float
    pending_notifications: int
