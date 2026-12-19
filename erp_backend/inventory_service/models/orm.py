import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class InventoryStatus(str, enum.Enum):
    quarantine = "quarantine"
    released = "released"
    in_use = "in_use"
    consumed = "consumed"
    expired = "expired"
    rejected = "rejected"


class InventoryNotificationStatus(str, enum.Enum):
    pending_validation = "pending_validation"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"


class Inventory(Base):
    """Stock lot for a raw material."""

    __tablename__ = "inventory"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(), primary_key=True, default=uuid.uuid4
    )
    raw_material_id: Mapped[uuid.UUID] = mapped_column(Uuid(), nullable=False)
    entry_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    exit_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expiration_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    source_purchase_operation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(), nullable=True, unique=True
    )
    status: Mapped[InventoryStatus] = mapped_column(
        Enum(
            InventoryStatus,
            name="inventory_status_enum",
            create_type=False,
        ),
        nullable=False,
        default=InventoryStatus.quarantine,
        server_default=InventoryStatus.quarantine.value,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    history: Mapped[list["InventoryHistory"]] = relationship(
        back_populates="inventory",
        cascade="all, delete-orphan",
    )


class InventoryHistory(Base):
    """Movement log entry for a stock lot."""

    __tablename__ = "inventory_history"

    log_inventory_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(), primary_key=True, default=uuid.uuid4
    )
    inventory_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(), ForeignKey("inventory.id"), nullable=False
    )
    exit_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    current_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    previous_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    reference_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reference_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(), nullable=True)

    inventory: Mapped["Inventory"] = relationship(back_populates="history")


class InventoryNotification(Base):
    __tablename__ = "inventory_notifications"

    notification_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(), primary_key=True, default=uuid.uuid4
    )
    purchase_operation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(), nullable=False, unique=True
    )
    raw_material_id: Mapped[uuid.UUID] = mapped_column(Uuid(), nullable=False)
    quantity_claimed: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    provider_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(), nullable=True)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    purchase_notes: Mapped[str | None] = mapped_column(nullable=True)
    expiration_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[InventoryNotificationStatus] = mapped_column(
        Enum(InventoryNotificationStatus, name="inventory_notification_status_enum"),
        nullable=False,
        default=InventoryNotificationStatus.pending_validation,
        server_default=InventoryNotificationStatus.pending_validation.value,
    )
    validated_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(), nullable=True)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(nullable=True)
    inventory_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(), ForeignKey("inventory.id"), nullable=True
    )
    quantity_accepted: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
