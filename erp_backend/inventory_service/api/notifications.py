from datetime import datetime, timezone
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from config import get_settings
from core.rbac import require_inventory_staff
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas

router = APIRouter(prefix="/notifications", tags=["notifications"])
logger = get_logger(__name__)
settings = get_settings()


def _get_notification_or_404(db: Session, notification_id: UUID) -> orm.InventoryNotification:
    row = (
        db.query(orm.InventoryNotification)
        .filter(orm.InventoryNotification.notification_id == notification_id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    return row


def _sync_purchase_notification_status(
    purchase_operation_id: UUID,
    notification_status: str,
    inventory_id: UUID | None = None,
) -> None:
    """Best-effort callback to purchase service for UI sync."""
    base_url = settings.purchase_service_url.rstrip("/")
    if not base_url.endswith("/api/v1"):
        base_url = f"{base_url}/api/v1"
    url = f"{base_url}/purchasing/internal/purchasing/{purchase_operation_id}/inventory-link"
    headers = {"X-Service-Key": settings.internal_service_key}
    payload = {
        "notification_status": notification_status,
        "inventory_id": str(inventory_id) if inventory_id else None,
    }
    try:
        with httpx.Client(timeout=settings.internal_request_timeout_seconds) as client:
            response = client.patch(url, json=payload, headers=headers)
            response.raise_for_status()
    except Exception as exc:
        logger.warning(
            "Failed to sync purchase inventory link for purchase %s to %s: %s",
            purchase_operation_id,
            url,
            exc,
        )


@router.get(
    "",
    response_model=schemas.PaginatedNotificationResponse,
    operation_id="ListInventoryNotifications",
)
def list_notifications(
    status_filter: orm.InventoryNotificationStatus | None = Query(default=None, alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    q = db.query(orm.InventoryNotification).order_by(orm.InventoryNotification.created_at.desc())
    if status_filter is not None:
        q = q.filter(orm.InventoryNotification.status == status_filter)
    total = q.count()
    rows = q.offset(skip).limit(limit).all()
    return schemas.PaginatedNotificationResponse(items=rows, total=total, skip=skip, limit=limit)


@router.get("/{notification_id}", response_model=schemas.NotificationResponse, operation_id="GetInventoryNotification")
def get_notification(
    notification_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    return _get_notification_or_404(db, notification_id)


@router.post("/{notification_id}/approve", response_model=schemas.InventoryResponse, operation_id="ApproveInventoryNotification")
def approve_notification(
    notification_id: UUID,
    payload: schemas.NotificationApproveRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_inventory_staff),
):
    row = _get_notification_or_404(db, notification_id)
    if row.status == orm.InventoryNotificationStatus.approved and row.inventory_id is not None:
        inventory = db.query(orm.Inventory).filter(orm.Inventory.id == row.inventory_id).first()
        if inventory is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Notification linked inventory not found")
        _sync_purchase_notification_status(
            row.purchase_operation_id,
            orm.InventoryNotificationStatus.approved.value,
            row.inventory_id,
        )
        return inventory
    if row.status != orm.InventoryNotificationStatus.pending_validation:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot approve notification in '{row.status.value}' status",
        )

    # Capture UUIDs before commit — post-commit lazy-reload breaks on SQLite (test DB).
    purchase_operation_id = row.purchase_operation_id
    notification_id = row.notification_id

    if payload.inventory_status not in (
        orm.InventoryStatus.quarantine,
        orm.InventoryStatus.released,
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Approved lots must start as 'quarantine' or 'released'",
        )
    if payload.quantity_accepted > row.quantity_claimed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"quantity_accepted ({payload.quantity_accepted}) exceeds "
                f"quantity_claimed ({row.quantity_claimed})"
            ),
        )

    inventory = orm.Inventory(
        raw_material_id=row.raw_material_id,
        quantity=payload.quantity_accepted,
        entry_date=payload.entry_date or datetime.now(timezone.utc),
        expiration_date=payload.expiration_date or row.expiration_date,
        source_purchase_operation_id=purchase_operation_id,
        status=payload.inventory_status,
    )
    db.add(inventory)
    db.flush()

    now = datetime.now(timezone.utc)
    row.status = orm.InventoryNotificationStatus.approved
    row.inventory_id = inventory.id
    row.quantity_accepted = payload.quantity_accepted
    row.validated_by_user_id = auth.user_id
    row.validated_at = now
    row.updated_at = now
    db.commit()
    db.refresh(inventory)
    _sync_purchase_notification_status(
        purchase_operation_id,
        orm.InventoryNotificationStatus.approved.value,
        inventory.id,
    )
    return inventory


@router.post("/{notification_id}/reject", response_model=schemas.NotificationResponse, operation_id="RejectInventoryNotification")
def reject_notification(
    notification_id: UUID,
    payload: schemas.NotificationRejectRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_inventory_staff),
):
    row = _get_notification_or_404(db, notification_id)
    if row.status == orm.InventoryNotificationStatus.rejected:
        return row
    if row.status != orm.InventoryNotificationStatus.pending_validation:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot reject notification in '{row.status.value}' status",
        )
    now = datetime.now(timezone.utc)
    row.status = orm.InventoryNotificationStatus.rejected
    row.rejection_reason = payload.reason
    row.validated_by_user_id = auth.user_id
    row.validated_at = now
    row.updated_at = now
    db.commit()
    db.refresh(row)
    _sync_purchase_notification_status(
        row.purchase_operation_id,
        orm.InventoryNotificationStatus.rejected.value,
        None,
    )
    return row
