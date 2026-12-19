from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.validators import find_duplicate_purchaser
from core.rbac import require_purchasing_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas

router = APIRouter(prefix="/purchasers", tags=["purchasers"])
logger = get_logger(__name__)


def _get_purchaser_or_404(db: Session, purchaser_id: UUID) -> orm.Purchaser:
    purchaser = db.query(orm.Purchaser).filter(orm.Purchaser.purchaser_id == purchaser_id).first()
    if purchaser is None:
        logger.warning("Purchaser not found: %s", purchaser_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchaser not found")
    return purchaser


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.PurchaserResponse],
    operation_id="GetAllPurchasers",
)
def get_all_purchasers(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Return purchasers ordered by last name with pagination."""
    q = (
        db.query(orm.Purchaser)
        .filter(orm.Purchaser.deleted_at.is_(None))
        .order_by(orm.Purchaser.last_name)
    )
    total = q.count()
    purchasers = q.offset(skip).limit(limit).all()
    logger.debug("Listed %s purchasers (skip=%s limit=%s total=%s)", len(purchasers), skip, limit, total)
    return schemas.PaginatedResponse(items=purchasers, total=total, skip=skip, limit=limit)


@router.get(
    "/{purchaser_id}",
    response_model=schemas.PurchaserResponse,
    operation_id="GetPurchaserByID",
)
def get_purchaser_by_id(
    purchaser_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Return a single purchaser by primary key."""
    purchaser = _get_purchaser_or_404(db, purchaser_id)
    logger.debug("Fetched purchaser: %s", purchaser_id)
    return purchaser


@router.post(
    "",
    response_model=schemas.PurchaserResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="AddNewPurchaser",
)
def add_new_purchaser(
    payload: schemas.PurchaserCreate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Create a new purchaser."""
    if find_duplicate_purchaser(db, payload.first_name, payload.last_name) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Purchaser name already exists")

    purchaser = orm.Purchaser(**payload.model_dump())
    db.add(purchaser)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        logger.warning("Duplicate purchaser on commit: %s %s", payload.first_name, payload.last_name)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Purchaser already exists") from exc
    db.refresh(purchaser)
    logger.info("Created purchaser: %s", purchaser.purchaser_id)
    return purchaser


@router.put(
    "/{purchaser_id}",
    response_model=schemas.PurchaserResponse,
    operation_id="UpdatePurchaser",
)
def update_purchaser(
    purchaser_id: UUID,
    payload: schemas.PurchaserUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Update an existing purchaser."""
    purchaser = _get_purchaser_or_404(db, purchaser_id)
    updates = payload.model_dump(exclude_unset=True)

    new_first = updates.get("first_name", purchaser.first_name)
    new_last = updates.get("last_name", purchaser.last_name)
    if find_duplicate_purchaser(db, new_first, new_last, exclude_id=purchaser_id) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Purchaser name already exists")

    for field, value in updates.items():
        setattr(purchaser, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Purchaser already exists") from exc
    db.refresh(purchaser)
    logger.info("Updated purchaser: %s", purchaser_id)
    return purchaser


@router.delete(
    "/{purchaser_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeletePurchaser",
)
def delete_purchaser(
    purchaser_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Soft-delete a purchaser (keeps history for existing purchases)."""
    from datetime import datetime, timezone

    purchaser = _get_purchaser_or_404(db, purchaser_id)
    purchaser.is_active = False
    purchaser.deleted_at = datetime.now(timezone.utc)
    db.commit()
    logger.info("Deleted purchaser: %s", purchaser_id)
