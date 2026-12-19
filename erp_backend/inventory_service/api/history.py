from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.helpers import apply_date_range, get_history_or_404, get_inventory_or_404
from core.rbac import require_inventory_list_reader, require_inventory_staff
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas

router = APIRouter(prefix="/inventory/history", tags=["inventory-history"])
logger = get_logger(__name__)


@router.get(
    "",
    response_model=schemas.PaginatedInventoryHistoryResponse,
    operation_id="GetAllInventoryHistory",
)
def get_all_inventory_history(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_list_reader),
):
    """Return inventory history rows with pagination (inventory, production, or admin)."""
    query = db.query(orm.InventoryHistory).order_by(orm.InventoryHistory.occurred_at.desc())
    total = query.count()
    rows = query.offset(skip).limit(limit).all()
    logger.debug("Listed %s inventory history rows (skip=%s limit=%s total=%s)", len(rows), skip, limit, total)
    return schemas.PaginatedInventoryHistoryResponse(
        items=rows, total=total, skip=skip, limit=limit
    )


@router.get(
    "/filter/by-exit-date",
    response_model=schemas.PaginatedInventoryHistoryResponse,
    operation_id="GetInventoryHistoryByExitOperationDate",
)
def get_inventory_history_by_occurred_at(
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Return history rows filtered by occurred_at range."""
    if start_date is None and end_date is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least start_date or end_date",
        )
    query = db.query(orm.InventoryHistory).order_by(orm.InventoryHistory.occurred_at)
    query = apply_date_range(
        query, orm.InventoryHistory.occurred_at, start_date, end_date
    )
    total = query.count()
    rows = query.offset(skip).limit(limit).all()
    logger.debug("Filtered %s history rows by occurred_at", len(rows))
    return schemas.PaginatedInventoryHistoryResponse(
        items=rows, total=total, skip=skip, limit=limit
    )


@router.get(
    "/{log_inventory_id}",
    response_model=schemas.InventoryHistoryResponse,
    operation_id="GetInventoryHistorybyID",
)
def get_inventory_history_by_id(
    log_inventory_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Return a single history row by log_inventory_id."""
    row = get_history_or_404(db, log_inventory_id)
    logger.debug("Fetched inventory history %s", log_inventory_id)
    return row


@router.post(
    "",
    response_model=schemas.InventoryHistoryResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="CreateInventoryHistory",
)
def create_inventory_history(
    payload: schemas.InventoryHistoryCreate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Record a new inventory movement."""
    get_inventory_or_404(db, payload.inventory_id)
    row = orm.InventoryHistory(
        inventory_id=payload.inventory_id,
        exit_quantity=payload.exit_quantity,
        current_quantity=payload.current_quantity,
        previous_quantity=payload.previous_quantity,
        occurred_at=payload.occurred_at,
        reference_type=payload.reference_type,
        reference_id=payload.reference_id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    logger.info("Created inventory history %s", row.log_inventory_id)
    return row


@router.put(
    "/{log_inventory_id}",
    response_model=schemas.InventoryHistoryResponse,
    operation_id="EditInventoryHistory",
)
def edit_inventory_history(
    log_inventory_id: UUID,
    payload: schemas.InventoryHistoryUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Update fields on an existing history row."""
    row = get_history_or_404(db, log_inventory_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update",
        )
    if "inventory_id" in updates:
        get_inventory_or_404(db, updates["inventory_id"])
    for field, value in updates.items():
        setattr(row, field, value)
    db.commit()
    db.refresh(row)
    logger.info("Updated inventory history %s", log_inventory_id)
    return row


@router.delete(
    "/{log_inventory_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeleteInventoryHistory",
)
def delete_inventory_history(
    log_inventory_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Delete a history row by log_inventory_id."""
    row = get_history_or_404(db, log_inventory_id)
    db.delete(row)
    db.commit()
    logger.info("Deleted inventory history %s", log_inventory_id)
