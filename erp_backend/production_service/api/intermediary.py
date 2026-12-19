from datetime import datetime, timezone
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.helpers import delete_intermediary_product_cascade, get_intermediary_product_or_404
from core.rbac import require_production_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas
from services.inventory_client import consume_inventory

router = APIRouter(prefix="/intermediary-products", tags=["intermediary-products"])
logger = get_logger(__name__)

_FROZEN_FIELDS = frozenset({"inventory_quantity", "inventory_id"})


def _compensate_delete(db: Session, row: orm.IntermediaryProduct) -> None:
    """Remove a production row after a failed inventory consume."""
    db.delete(row)
    db.commit()


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.IntermediaryProductResponse],
    operation_id="GetAllIntermediaryProducts",
)
def get_all_intermediary_products(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Return intermediary products with optional pagination (skip/limit)."""
    query = db.query(orm.IntermediaryProduct)
    total = query.count()
    rows = (
        query.order_by(orm.IntermediaryProduct.production_date.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    logger.debug("Listed %s intermediary products (skip=%s limit=%s total=%s)", len(rows), skip, limit, total)
    return schemas.PaginatedResponse(items=rows, total=total, skip=skip, limit=limit)


@router.post(
    "",
    response_model=schemas.IntermediaryProductResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="CreateIntermediaryProduct",
)
def create_intermediary_product(
    payload: schemas.IntermediaryProductCreate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Insert production row, then consume inventory; compensate on consume failure."""
    row = orm.IntermediaryProduct(
        raw_material_id=payload.raw_material_id,
        inventory_id=payload.inventory_id,
        production_date=payload.production_date or datetime.now(timezone.utc),
        expiration_date=payload.expiration_date,
        inventory_quantity=payload.inventory_quantity,
        intermediary_product_quantity=payload.intermediary_product_quantity,
        unit_cost=payload.unit_cost,
        total_cost=payload.total_cost,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    try:
        consume_inventory(
            inventory_id=payload.inventory_id,
            quantity=payload.inventory_quantity,
            reference_id=row.intermediary_product_id,
            reference_type="intermediary_product",
        )
    except httpx.HTTPStatusError as exc:
        _compensate_delete(db, row)
        detail = exc.response.json().get("detail", str(exc)) if exc.response.content else str(exc)
        code = (
            status.HTTP_409_CONFLICT
            if exc.response.status_code == status.HTTP_409_CONFLICT
            else status.HTTP_502_BAD_GATEWAY
        )
        raise HTTPException(status_code=code, detail=detail) from exc
    except Exception as exc:
        _compensate_delete(db, row)
        logger.warning("Inventory consume call failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Inventory service unavailable — production record rolled back",
        ) from exc

    logger.info("Created intermediary product %s", row.intermediary_product_id)
    return row


@router.get(
    "/{intermediary_product_id}",
    response_model=schemas.IntermediaryProductResponse,
    operation_id="GetProductByID",
)
def get_product_by_id(
    intermediary_product_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Return a single intermediary product by primary key."""
    row = get_intermediary_product_or_404(db, intermediary_product_id)
    logger.debug("Fetched intermediary product: %s", intermediary_product_id)
    return row


@router.put(
    "/{intermediary_product_id}",
    response_model=schemas.IntermediaryProductResponse,
    operation_id="UpdateIntermediaryProduct",
)
def update_intermediary_product(
    intermediary_product_id: UUID,
    payload: schemas.IntermediaryProductUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Update fields on an existing intermediary product."""
    row = get_intermediary_product_or_404(db, intermediary_product_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update",
        )
    frozen = _FROZEN_FIELDS & updates.keys()
    if frozen:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot change frozen fields after create: {', '.join(sorted(frozen))}",
        )
    for field, value in updates.items():
        setattr(row, field, value)
    db.commit()
    db.refresh(row)
    logger.info("Updated intermediary product %s", intermediary_product_id)
    return row


@router.delete(
    "/{intermediary_product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeleteIntermediaryProduct",
)
def delete_intermediary_product(
    intermediary_product_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Delete an intermediary product and its related history and waste links."""
    row = get_intermediary_product_or_404(db, intermediary_product_id)
    delete_intermediary_product_cascade(db, row)
    db.commit()
    logger.info("Deleted intermediary product %s", intermediary_product_id)
