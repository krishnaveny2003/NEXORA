"""Shared notification persistence used by API handlers."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from models import orm, schemas


def create_or_get_internal_notification(
    db: Session, payload: schemas.InternalNotificationCreate
) -> tuple[orm.InventoryNotification, bool]:
    """
    Insert a pending_validation notification or return an existing row for the purchase.

    Returns (row, created) where created is False when the purchase_operation_id already exists.
    """
    existing = (
        db.query(orm.InventoryNotification)
        .filter(orm.InventoryNotification.purchase_operation_id == payload.purchase_operation_id)
        .first()
    )
    if existing is not None:
        return existing, False

    row = orm.InventoryNotification(
        purchase_operation_id=payload.purchase_operation_id,
        raw_material_id=payload.raw_material_id,
        quantity_claimed=payload.quantity_claimed,
        provider_id=payload.provider_id,
        unit_price=payload.unit_price,
        purchase_notes=payload.purchase_notes,
        expiration_date=payload.expiration_date,
        received_at=payload.received_at,
        status=orm.InventoryNotificationStatus.pending_validation,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row, True


def get_notification_or_none(db: Session, notification_id: UUID) -> orm.InventoryNotification | None:
    """Load a notification by primary key."""
    return (
        db.query(orm.InventoryNotification)
        .filter(orm.InventoryNotification.notification_id == notification_id)
        .first()
    )
