from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.helpers import get_intermediary_product_or_404, get_final_product_or_404, get_waste_or_404
from core.rbac import require_production_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas

router = APIRouter(prefix="/waste", tags=["waste"])
logger = get_logger(__name__)


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.WasteResponse],
    operation_id="GetAllWaste",
)
def get_all_waste(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Return waste records with optional pagination (skip/limit)."""
    query = db.query(orm.Waste)
    total = query.count()
    rows = query.order_by(orm.Waste.waste_id).offset(skip).limit(limit).all()
    logger.debug("Listed %s waste records (skip=%s limit=%s total=%s)", len(rows), skip, limit, total)
    return schemas.PaginatedResponse(items=rows, total=total, skip=skip, limit=limit)


@router.post(
    "",
    response_model=schemas.WasteResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="CreateWaste",
)
def create_waste(
    payload: schemas.WasteCreate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Create a waste record linked to intermediary or final production."""
    if payload.intermediary_product_id is not None:
        get_intermediary_product_or_404(db, payload.intermediary_product_id)
    if payload.final_product_id is not None:
        get_final_product_or_404(db, payload.final_product_id)
    row = orm.Waste(
        intermediary_product_id=payload.intermediary_product_id,
        final_product_id=payload.final_product_id,
        quantity=payload.quantity,
        price=payload.price,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    logger.info("Created waste %s", row.waste_id)
    return row


@router.get(
    "/{waste_id}",
    response_model=schemas.WasteResponse,
    operation_id="GetWasteByID",
)
def get_waste_by_id(
    waste_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Return a single waste record by primary key."""
    row = get_waste_or_404(db, waste_id)
    logger.debug("Fetched waste: %s", waste_id)
    return row


@router.put(
    "/{waste_id}",
    response_model=schemas.WasteResponse,
    operation_id="UpdateWaste",
)
def update_waste(
    waste_id: UUID,
    payload: schemas.WasteUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Update fields on an existing waste record."""
    row = get_waste_or_404(db, waste_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update",
        )
    if updates.get("intermediary_product_id") is not None:
        get_intermediary_product_or_404(db, updates["intermediary_product_id"])
    if updates.get("final_product_id") is not None:
        get_final_product_or_404(db, updates["final_product_id"])
    for field, value in updates.items():
        setattr(row, field, value)
    db.commit()
    db.refresh(row)
    logger.info("Updated waste %s", waste_id)
    return row


@router.delete(
    "/{waste_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeleteWaste",
)
def delete_waste(
    waste_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Delete a waste record by primary key."""
    row = get_waste_or_404(db, waste_id)
    db.delete(row)
    db.commit()
    logger.info("Deleted waste %s", waste_id)
