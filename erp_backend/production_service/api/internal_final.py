from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.helpers import get_final_product_or_404
from core.internal_auth import require_internal_service_key
from db.session import get_db
from logger import get_logger
from models import orm, schemas

router = APIRouter(prefix="/internal/final-products", tags=["internal-final-products"])
logger = get_logger(__name__)


@router.post(
    "/{final_product_id}/consume",
    response_model=schemas.FinalHistoryResponse,
    operation_id="InternalConsumeFinalProduct",
)
def internal_consume_final_product(
    final_product_id: UUID,
    payload: schemas.FinalProductConsumeRequest,
    db: Session = Depends(get_db),
    _auth: None = Depends(require_internal_service_key),
):
    """Decrement final product quantity and write history (sales fulfillment)."""
    row = get_final_product_or_404(db, final_product_id)
    quantity = Decimal(str(payload.quantity))
    if quantity > row.final_product_quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Insufficient quantity: requested {payload.quantity}, "
                f"available {row.final_product_quantity}"
            ),
        )

    previous = row.final_product_quantity
    row.final_product_quantity = round(row.final_product_quantity - quantity, 10)
    history = orm.FinalHistory(
        final_product_id=row.final_product_id,
        exit_quantity=quantity,
        previous_quantity=previous,
        current_quantity=row.final_product_quantity,
        occurred_at=datetime.now(timezone.utc),
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    logger.info(
        "Consumed %.4f from final product %s (ref=%s/%s) remaining=%.4f",
        payload.quantity,
        row.final_product_id,
        payload.reference_type,
        payload.reference_id,
        row.final_product_quantity,
    )
    return history


@router.post(
    "/{final_product_id}/restore",
    response_model=schemas.FinalHistoryResponse,
    operation_id="InternalRestoreFinalProduct",
)
def internal_restore_final_product(
    final_product_id: UUID,
    payload: schemas.FinalProductRestoreRequest,
    db: Session = Depends(get_db),
    _auth: None = Depends(require_internal_service_key),
):
    """Increment final product quantity; history exit_quantity is negative for restore."""
    row = get_final_product_or_404(db, final_product_id)
    previous = row.final_product_quantity
    quantity = Decimal(str(payload.quantity))
    row.final_product_quantity = round(row.final_product_quantity + quantity, 10)
    history = orm.FinalHistory(
        final_product_id=row.final_product_id,
        exit_quantity=-quantity,
        previous_quantity=previous,
        current_quantity=row.final_product_quantity,
        occurred_at=datetime.now(timezone.utc),
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    logger.info(
        "Restored %.4f to final product %s remaining=%.4f",
        payload.quantity,
        row.final_product_id,
        row.final_product_quantity,
    )
    return history
