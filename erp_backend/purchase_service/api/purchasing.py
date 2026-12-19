import json
from datetime import datetime, timezone
from typing import Iterator
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from core.rbac import require_purchasing_department
from core.internal_auth import require_internal_service_key
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas
from models.orm import OutboxStatus, PurchaseStatus
from config import get_settings

router = APIRouter(prefix="/purchasing", tags=["purchasing"])
logger = get_logger(__name__)
settings = get_settings()

# Status transitions that are allowed (from → set of allowed next states)
_ALLOWED_TRANSITIONS: dict[PurchaseStatus, set[PurchaseStatus]] = {
    PurchaseStatus.pending: {PurchaseStatus.confirmed, PurchaseStatus.cancelled},
    PurchaseStatus.confirmed: {PurchaseStatus.received, PurchaseStatus.cancelled},
    PurchaseStatus.received: {PurchaseStatus.paid},
    PurchaseStatus.paid: set(),
    PurchaseStatus.cancelled: set(),
}


def _purchase_query(db: Session):
    return db.query(orm.Purchasing).options(joinedload(orm.Purchasing.purchaser_ref))


def _get_purchase_or_404(db: Session, operation_id: UUID) -> orm.Purchasing:
    purchase = _purchase_query(db).filter(orm.Purchasing.operation_id == operation_id).first()
    if purchase is None:
        logger.warning("Purchase operation not found: %s", operation_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase operation not found")
    return purchase


def _validate_fk(db: Session, payload: schemas.PurchasingCreate | schemas.PurchasingUpdate) -> None:
    """Raise 400 if the referenced raw_material, provider, or purchaser does not exist."""
    raw_material_id = getattr(payload, "raw_material_id", None)
    provider_id = getattr(payload, "provider_id", None)
    purchaser_id = getattr(payload, "purchaser_id", None)

    if raw_material_id is not None:
        exists = db.query(orm.RawMaterial).filter(orm.RawMaterial.raw_material_id == raw_material_id).first()
        if exists is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Raw material not found")

    if provider_id is not None:
        exists = db.query(orm.Provider).filter(orm.Provider.provider_id == provider_id).first()
        if exists is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provider not found")

    if purchaser_id is not None:
        exists = db.query(orm.Purchaser).filter(orm.Purchaser.purchaser_id == purchaser_id).first()
        if exists is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Purchaser not found")


def _ndjson_stream(query, schema) -> Iterator[str]:
    """Yield newline-delimited JSON records from a SQLAlchemy query."""
    for row in query.yield_per(100):
        yield json.dumps(schema.model_validate(row).model_dump(mode="json"), default=str) + "\n"


def _inventory_notify_payload(purchase: orm.Purchasing) -> dict:
    raw_material_id = str(purchase.raw_material_id)
    return {
        "purchase_operation_id": str(purchase.operation_id),
        "raw_material_id": raw_material_id,
        # Backward-compatible duplicate for inventory schemas still expecting raw_material.
        "raw_material": raw_material_id,
        "quantity_claimed": purchase.quantity,
        "provider_id": str(purchase.provider_id),
        "unit_price": purchase.unit_price,
        "purchase_notes": purchase.notes,
        "expiration_date": purchase.expiration_date.isoformat() if purchase.expiration_date else None,
        "received_at": datetime.now(timezone.utc).isoformat(),
    }


def _deliver_inventory_notification(
    db: Session,
    purchase: orm.Purchasing,
    outbox: orm.IntegrationOutbox,
) -> None:
    """Attempt HTTP notify and update outbox + purchase link fields."""
    base_url = settings.inventory_service_url.rstrip("/")
    if not base_url.endswith("/api/v1"):
        base_url = f"{base_url}/api/v1"
    url = f"{base_url}/internal/notifications"
    headers = {"X-Service-Key": settings.internal_service_key}
    now = datetime.now(timezone.utc)

    try:
        with httpx.Client(timeout=settings.internal_request_timeout_seconds) as client:
            response = client.post(url, json=outbox.payload, headers=headers)
            response.raise_for_status()
            body = response.json()
    except Exception as exc:
        outbox.status = OutboxStatus.failed
        outbox.last_error = str(exc)[:2000]
        outbox.attempts = (outbox.attempts or 0) + 1
        outbox.updated_at = now
        outbox.next_retry_at = now
        purchase.updated_at = now
        db.commit()
        db.refresh(purchase)
        logger.warning(
            "Failed to emit inventory notification for purchase %s to %s: %s",
            purchase.operation_id,
            url,
            exc,
        )
        return

    outbox.status = OutboxStatus.sent
    outbox.last_error = None
    outbox.attempts = (outbox.attempts or 0) + 1
    outbox.updated_at = now
    outbox.next_retry_at = None
    purchase.inventory_notification_id = body.get("notification_id")
    purchase.inventory_notification_status = body.get("status")
    purchase.updated_at = now
    db.commit()
    db.refresh(purchase)


def _emit_inventory_notification(db: Session, purchase: orm.Purchasing) -> None:
    """Create a pending outbox row and attempt inventory notification delivery."""
    outbox = orm.IntegrationOutbox(
        event_type="inventory_notify",
        aggregate_id=purchase.operation_id,
        payload=_inventory_notify_payload(purchase),
        status=OutboxStatus.pending,
        attempts=0,
    )
    db.add(outbox)
    db.flush()
    _deliver_inventory_notification(db, purchase, outbox)


# ---------------------------------------------------------------------------
# Read endpoints
# ---------------------------------------------------------------------------

@router.get(
    "/stats",
    response_model=schemas.PurchaseStats,
    operation_id="GetPurchaseStats",
)
def get_purchase_stats(db: Session = Depends(get_db), _auth: AuthContext = Depends(require_purchasing_department)):
    """Return aggregated purchase KPIs: totals, by-status counts, top provider and material."""
    totals = db.query(
        func.count(orm.Purchasing.operation_id),
        func.coalesce(func.sum(orm.Purchasing.quantity * orm.Purchasing.unit_price), 0),
        func.coalesce(func.sum(orm.Purchasing.quantity), 0),
    ).one()

    by_status_rows = (
        db.query(orm.Purchasing.status, func.count(orm.Purchasing.operation_id))
        .group_by(orm.Purchasing.status)
        .all()
    )
    by_status = {row[0].value: row[1] for row in by_status_rows}

    top_provider_row = (
        db.query(orm.Purchasing.provider_id, func.count(orm.Purchasing.operation_id).label("cnt"))
        .group_by(orm.Purchasing.provider_id)
        .order_by(func.count(orm.Purchasing.operation_id).desc())
        .first()
    )
    top_material_row = (
        db.query(orm.Purchasing.raw_material_id, func.count(orm.Purchasing.operation_id).label("cnt"))
        .group_by(orm.Purchasing.raw_material_id)
        .order_by(func.count(orm.Purchasing.operation_id).desc())
        .first()
    )

    logger.debug("Computed purchase stats")
    return schemas.PurchaseStats(
        total_operations=int(totals[0]),
        total_spent=round(float(totals[1]), 2),
        total_quantity=round(float(totals[2]), 2),
        by_status=by_status,
        top_provider_id=top_provider_row[0] if top_provider_row else None,
        top_raw_material_id=top_material_row[0] if top_material_row else None,
    )


@router.get(
    "/outbox",
    response_model=schemas.PaginatedResponse[schemas.OutboxResponse],
    operation_id="ListIntegrationOutbox",
)
def list_integration_outbox(
    status_filter: OutboxStatus | None = Query(default=None, alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """List integration outbox rows, optionally filtered by status (pending|sent|failed)."""
    q = db.query(orm.IntegrationOutbox).order_by(orm.IntegrationOutbox.created_at.desc())
    if status_filter is not None:
        q = q.filter(orm.IntegrationOutbox.status == status_filter)
    total = q.count()
    items = q.offset(skip).limit(limit).all()
    return schemas.PaginatedResponse(items=items, total=total, skip=skip, limit=limit)


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.PurchasingResponse],
    operation_id="GetAllPurchaseOperations",
)
def get_all_purchase_operations(
    status_filter: PurchaseStatus | None = Query(default=None, alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Return purchase operations with optional status filter and pagination (skip/limit)."""
    q = _purchase_query(db).order_by(orm.Purchasing.created_at.desc())
    if status_filter is not None:
        q = q.filter(orm.Purchasing.status == status_filter)
    total = q.count()
    purchases = q.offset(skip).limit(limit).all()
    logger.debug(
        "Listed %s purchase operations (status_filter=%s skip=%s limit=%s total=%s)",
        len(purchases),
        status_filter,
        skip,
        limit,
        total,
    )
    return schemas.PaginatedResponse(items=purchases, total=total, skip=skip, limit=limit)


@router.get(
    "/filter/by-date",
    operation_id="FilterPurchasesByDate",
)
def filter_purchases_by_date(
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Stream purchase operations filtered by created_at date range (NDJSON)."""
    if start_date is None and end_date is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least start_date or end_date",
        )
    q = _purchase_query(db).order_by(orm.Purchasing.created_at)
    if start_date is not None:
        q = q.filter(orm.Purchasing.created_at >= start_date)
    if end_date is not None:
        q = q.filter(orm.Purchasing.created_at <= end_date)

    logger.info("Streaming purchases by date: start=%s end=%s", start_date, end_date)
    return StreamingResponse(
        _ndjson_stream(q, schemas.PurchasingResponse),
        media_type="application/x-ndjson",
    )


@router.get(
    "/{operation_id}",
    response_model=schemas.PurchasingResponse,
    operation_id="GetPurchaseOperationByID",
)
def get_purchase_operation_by_id(
    operation_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Return a single purchase operation by primary key."""
    purchase = _get_purchase_or_404(db, operation_id)
    logger.debug("Fetched purchase operation: %s", operation_id)
    return purchase


# ---------------------------------------------------------------------------
# Write endpoints
# ---------------------------------------------------------------------------

@router.post(
    "",
    response_model=schemas.PurchasingResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="CreatePurchaseOperation",
)
def create_purchase_operation(
    payload: schemas.PurchasingCreate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_purchasing_department),
):
    """Record a new purchase operation with status=pending."""
    _validate_fk(db, payload)
    purchase = orm.Purchasing(
        raw_material_id=payload.raw_material_id,
        provider_id=payload.provider_id,
        quantity=payload.quantity,
        unit_price=payload.unit_price,
        notes=payload.notes,
        expiration_date=payload.expiration_date,
        purchaser_id=payload.purchaser_id,
        created_by=auth.display_name,
        status=PurchaseStatus.pending,
    )
    db.add(purchase)
    db.commit()
    logger.info("Created purchase operation: %s", purchase.operation_id)
    return _get_purchase_or_404(db, purchase.operation_id)


@router.put(
    "/{operation_id}",
    response_model=schemas.PurchasingResponse,
    operation_id="UpdatePurchaseOperation",
)
def update_purchase_operation(
    operation_id: UUID,
    payload: schemas.PurchasingUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Update fields of a purchase operation (only allowed when status=pending)."""
    purchase = _get_purchase_or_404(db, operation_id)

    if purchase.status != PurchaseStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot edit a purchase in '{purchase.status.value}' status",
        )

    _validate_fk(db, payload)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(purchase, field, value)

    purchase.updated_at = datetime.now(timezone.utc)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Update conflict") from exc
    db.refresh(purchase)
    logger.info("Updated purchase operation: %s", operation_id)
    return purchase


@router.patch(
    "/{operation_id}/status",
    response_model=schemas.PurchasingResponse,
    operation_id="UpdatePurchaseStatus",
)
def update_purchase_status(
    operation_id: UUID,
    payload: schemas.PurchasingStatusUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Advance a purchase operation to the next lifecycle status."""
    purchase = _get_purchase_or_404(db, operation_id)
    allowed = _ALLOWED_TRANSITIONS.get(purchase.status, set())

    if payload.status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot transition from '{purchase.status.value}' to '{payload.status.value}'. "
                f"Allowed next states: {[s.value for s in allowed] or 'none'}"
            ),
        )

    purchase.status = payload.status
    purchase.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(purchase)
    if payload.status == PurchaseStatus.received:
        _emit_inventory_notification(db, purchase)
    logger.info("Purchase %s status → %s", operation_id, payload.status.value)
    return purchase


@router.post(
    "/{operation_id}/retry-inventory-notify",
    response_model=schemas.PurchasingResponse,
    operation_id="RetryPurchaseInventoryNotify",
)
def retry_inventory_notify(
    operation_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Retry a failed/pending inventory notification for a received purchase."""
    purchase = _get_purchase_or_404(db, operation_id)
    if purchase.status != PurchaseStatus.received:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Inventory notify retry is only allowed for purchases in 'received' status",
        )

    outbox = (
        db.query(orm.IntegrationOutbox)
        .filter(
            orm.IntegrationOutbox.aggregate_id == operation_id,
            orm.IntegrationOutbox.event_type == "inventory_notify",
            orm.IntegrationOutbox.status.in_([OutboxStatus.pending, OutboxStatus.failed]),
        )
        .order_by(orm.IntegrationOutbox.created_at.desc())
        .first()
    )
    if outbox is None:
        _emit_inventory_notification(db, purchase)
    else:
        outbox.payload = _inventory_notify_payload(purchase)
        outbox.status = OutboxStatus.pending
        outbox.updated_at = datetime.now(timezone.utc)
        db.flush()
        _deliver_inventory_notification(db, purchase, outbox)

    return _get_purchase_or_404(db, operation_id)


@router.patch(
    "/internal/purchasing/{operation_id}/inventory-link",
    response_model=schemas.PurchasingResponse,
    operation_id="InternalUpdatePurchaseInventoryLink",
)
def update_purchase_inventory_link(
    operation_id: UUID,
    payload: schemas.InternalInventoryLinkUpdate,
    db: Session = Depends(get_db),
    _auth: None = Depends(require_internal_service_key),
):
    """Internal callback from inventory service to keep purchase UI status in sync."""
    purchase = _get_purchase_or_404(db, operation_id)
    purchase.inventory_notification_status = payload.notification_status
    if payload.inventory_id is not None:
        purchase.inventory_id = payload.inventory_id
    purchase.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(purchase)
    return purchase


@router.delete(
    "/{operation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeletePurchaseOperation",
)
def delete_purchase_operation(
    operation_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Delete a purchase operation (only allowed when status=pending or cancelled)."""
    purchase = _get_purchase_or_404(db, operation_id)

    if purchase.status not in {PurchaseStatus.pending, PurchaseStatus.cancelled}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot delete a purchase in '{purchase.status.value}' status",
        )

    db.delete(purchase)
    db.commit()
    logger.info("Deleted purchase operation: %s", operation_id)
