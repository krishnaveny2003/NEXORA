from datetime import datetime, timezone
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.helpers import delete_final_product_cascade, get_final_product_or_404
from core.rbac import require_production_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas
from services.inventory_client import consume_inventory

router = APIRouter(prefix="/final-products", tags=["final-products"])
logger = get_logger(__name__)

_FROZEN_FIELDS = frozenset({"inventory_quantity", "inventory_id"})


def _compensate_delete(db: Session, row: orm.FinalProduct) -> None:
    """Remove a production row after a failed inventory consume."""
    db.delete(row)
    db.commit()


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.FinalProductResponse],
    operation_id="GetAllFinalProduct",
)
def get_all_final_product(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Return final products with optional pagination (skip/limit)."""
    query = db.query(orm.FinalProduct)
    total = query.count()
    rows = (
        query.order_by(orm.FinalProduct.production_date.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    logger.debug("Listed %s final products (skip=%s limit=%s total=%s)", len(rows), skip, limit, total)
    return schemas.PaginatedResponse(items=rows, total=total, skip=skip, limit=limit)


@router.post(
    "",
    response_model=schemas.FinalProductResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="CreateFinalProduct",
)
def create_final_product(
    payload: schemas.FinalProductCreate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Insert production row, then consume inventory; compensate on consume failure."""
    row = orm.FinalProduct(
        raw_material_id=payload.raw_material_id,
        inventory_id=payload.inventory_id,
        production_date=payload.production_date or datetime.now(timezone.utc),
        expiration_date=payload.expiration_date,
        inventory_quantity=payload.inventory_quantity,
        final_product_quantity=payload.final_product_quantity,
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
            reference_id=row.final_product_id,
            reference_type="final_product",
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

    logger.info("Created final product %s", row.final_product_id)
    return row


@router.get(
    "/{final_product_id}",
    response_model=schemas.FinalProductResponse,
    operation_id="GetFinalProductByID",
)
def get_final_product_by_id(
    final_product_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Return a single final product by primary key."""
    row = get_final_product_or_404(db, final_product_id)
    logger.debug("Fetched final product: %s", final_product_id)
    return row


@router.put(
    "/{final_product_id}",
    response_model=schemas.FinalProductResponse,
    operation_id="UpdateFinalProduct",
)
def update_final_product(
    final_product_id: UUID,
    payload: schemas.FinalProductUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Update fields on an existing final product."""
    row = get_final_product_or_404(db, final_product_id)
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
    logger.info("Updated final product %s", final_product_id)
    return row


@router.delete(
    "/{final_product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeleteFinalProduct",
)
def delete_final_product(
    final_product_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Delete a final product and its related history and waste links."""
    row = get_final_product_or_404(db, final_product_id)
    delete_final_product_cascade(db, row)
    db.commit()
    logger.info("Deleted final product %s", final_product_id)
