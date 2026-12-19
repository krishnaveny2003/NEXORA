from datetime import datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Query, Session

from models import orm


def get_inventory_or_404(db: Session, inventory_id: UUID) -> orm.Inventory:
    """Load an inventory row by primary key or raise 404."""
    row = db.query(orm.Inventory).filter(orm.Inventory.id == inventory_id).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found",
        )
    return row


def get_history_or_404(db: Session, log_inventory_id: UUID) -> orm.InventoryHistory:
    """Load a history row by primary key or raise 404."""
    row = (
        db.query(orm.InventoryHistory)
        .filter(orm.InventoryHistory.log_inventory_id == log_inventory_id)
        .first()
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory history not found",
        )
    return row


def apply_date_range(
    query: Query,
    column,
    start_date: datetime | None,
    end_date: datetime | None,
) -> Query:
    """Filter a query by an inclusive datetime range on the given column."""
    if start_date is not None:
        query = query.filter(column >= start_date)
    if end_date is not None:
        query = query.filter(column <= end_date)
    return query
