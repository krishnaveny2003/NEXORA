from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.helpers import apply_date_range, get_inventory_or_404
from core.internal_auth import require_internal_service_key
from core.rbac import require_inventory_list_reader, require_inventory_staff
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas
from models.orm import InventoryStatus

router = APIRouter(prefix="/inventory", tags=["inventory"])
logger = get_logger(__name__)

_CONSUMABLE_STATUSES = frozenset({InventoryStatus.released, InventoryStatus.in_use})
_BLOCKED_CONSUME_STATUSES = frozenset(
    {
        InventoryStatus.quarantine,
        InventoryStatus.expired,
        InventoryStatus.rejected,
        InventoryStatus.consumed,
    }
)

ALLOWED_STATUS_TRANSITIONS: dict[InventoryStatus, set[InventoryStatus]] = {
    InventoryStatus.quarantine: {
        InventoryStatus.released,
        InventoryStatus.rejected,
        InventoryStatus.expired,
    },
    InventoryStatus.released: {
        InventoryStatus.in_use,
        InventoryStatus.quarantine,
        InventoryStatus.expired,
    },
    InventoryStatus.in_use: {
        InventoryStatus.consumed,
        InventoryStatus.released,
    },
    InventoryStatus.consumed: set(),
    InventoryStatus.rejected: set(),
    InventoryStatus.expired: set(),
}


def _validate_status_transition(current: InventoryStatus, new: InventoryStatus) -> None:
    if current == new:
        return
    allowed = ALLOWED_STATUS_TRANSITIONS.get(current, set())
    if new not in allowed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invalid status transition: '{current.value}' → '{new.value}'",
        )


@router.get(
    "",
    response_model=schemas.PaginatedInventoryResponse,
    operation_id="GetAllInventory",
)
def get_all_inventory(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_list_reader),
):
    """Return inventory rows with optional pagination (skip/limit)."""
    query = db.query(orm.Inventory).order_by(orm.Inventory.entry_date.desc())
    total = query.count()
    rows = query.offset(skip).limit(limit).all()
    logger.debug("Listed %s inventory rows (skip=%s limit=%s total=%s)", len(rows), skip, limit, total)
    return schemas.PaginatedInventoryResponse(items=rows, total=total, skip=skip, limit=limit)


@router.get(
    "/filter/by-entry-date",
    response_model=schemas.PaginatedInventoryResponse,
    operation_id="GetInventoryByEntryDate",
)
def get_inventory_by_entry_date(
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Return inventory rows filtered by entry_date range."""
    if start_date is None and end_date is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least start_date or end_date",
        )
    query = db.query(orm.Inventory).order_by(orm.Inventory.entry_date)
    query = apply_date_range(query, orm.Inventory.entry_date, start_date, end_date)
    total = query.count()
    rows = query.offset(skip).limit(limit).all()
    logger.debug("Filtered %s inventory rows by entry_date", len(rows))
    return schemas.PaginatedInventoryResponse(items=rows, total=total, skip=skip, limit=limit)


@router.get(
    "/{inventory_id}",
    response_model=schemas.InventoryResponse,
    operation_id="GetInventoryByID",
)
def get_inventory_by_id(
    inventory_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Return a single inventory row by id."""
    row = get_inventory_or_404(db, inventory_id)
    logger.debug("Fetched inventory %s", inventory_id)
    return row


@router.post(
    "",
    response_model=schemas.InventoryResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="createInventory",
)
def create_inventory(
    payload: schemas.InventoryCreate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Create a new inventory record."""
    row = orm.Inventory(
        raw_material_id=payload.raw_material_id,
        quantity=payload.quantity,
        entry_date=payload.entry_date or datetime.now(timezone.utc),
        exit_date=payload.exit_date,
        expiration_date=payload.expiration_date,
        status=payload.status or InventoryStatus.quarantine,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    logger.info("Created inventory %s", row.id)
    return row


@router.put(
    "/{inventory_id}",
    response_model=schemas.InventoryResponse,
    operation_id="EditInventory",
)
def edit_inventory(
    inventory_id: UUID,
    payload: schemas.InventoryUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Update fields on an existing inventory row."""
    row = get_inventory_or_404(db, inventory_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update",
        )
    if "status" in updates and updates["status"] is not None:
        _validate_status_transition(row.status, updates["status"])
    for field, value in updates.items():
        setattr(row, field, value)
    db.commit()
    db.refresh(row)
    logger.info("Updated inventory %s", inventory_id)
    return row


@router.delete(
    "/{inventory_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeleteInventory",
)
def delete_inventory(
    inventory_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Delete an inventory row and its history (cascade)."""
    row = get_inventory_or_404(db, inventory_id)
    db.delete(row)
    db.commit()
    logger.info("Deleted inventory %s", inventory_id)


@router.post(
    "/internal/consume",
    response_model=schemas.ConsumeResponse,
    operation_id="InternalConsumeInventory",
)
def internal_consume_inventory(
    payload: schemas.ConsumeRequest,
    db: Session = Depends(get_db),
    _auth: None = Depends(require_internal_service_key),
):
    """Internal endpoint: decrement inventory quantity and log a withdrawal history entry.

    Called by production_service when a production batch is created.
    Only released/in_use lots with quantity > 0 may be consumed.
    """
    row = db.query(orm.Inventory).filter(orm.Inventory.id == payload.inventory_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory lot not found")

    if row.status in _BLOCKED_CONSUME_STATUSES or row.status not in _CONSUMABLE_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot consume inventory in '{row.status.value}' status",
        )
    if row.quantity <= 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot consume inventory with zero quantity",
        )
    consume_quantity = Decimal(str(payload.quantity))
    if consume_quantity > row.quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Insufficient quantity: requested {payload.quantity}, available {row.quantity}",
        )

    previous = row.quantity
    previous_status = row.status
    row.quantity = round(row.quantity - consume_quantity, 10)
    if row.quantity == 0:
        row.status = InventoryStatus.consumed
    elif previous_status == InventoryStatus.released:
        row.status = InventoryStatus.in_use

    now = datetime.now(timezone.utc)
    history = orm.InventoryHistory(
        inventory_id=row.id,
        exit_quantity=consume_quantity,
        previous_quantity=previous,
        current_quantity=row.quantity,
        occurred_at=now,
        reference_type=payload.reference_type,
        reference_id=payload.reference_id,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    logger.info(
        "Consumed %.4f from inventory %s (ref=%s/%s) remaining=%.4f",
        payload.quantity, row.id, payload.reference_type, payload.reference_id, row.quantity,
    )
    return schemas.ConsumeResponse(
        inventory_id=row.id,
        previous_quantity=previous,
        consumed_quantity=payload.quantity,
        new_quantity=row.quantity,
        log_inventory_id=history.log_inventory_id,
    )
