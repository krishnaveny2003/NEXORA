import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, CheckConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IntermediaryProduct(Base):
    """Semi-finished product from raw material and inventory."""

    __tablename__ = "intermediary_products"

    intermediary_product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    raw_material_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    inventory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    production_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    expiration_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    inventory_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    intermediary_product_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    total_cost: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    history: Mapped[list["IntermediaryHistory"]] = relationship(
        back_populates="intermediary_product"
    )
    waste_records: Mapped[list["Waste"]] = relationship(
        back_populates="intermediary_product",
        foreign_keys="Waste.intermediary_product_id",
    )


class IntermediaryHistory(Base):
    """Movement log for intermediary products."""

    __tablename__ = "intermediary_history"

    log_intermediary_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    intermediary_product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("intermediary_products.intermediary_product_id"),
        nullable=False,
    )
    exit_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    current_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    previous_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    intermediary_product: Mapped["IntermediaryProduct"] = relationship(
        back_populates="history"
    )


class FinalProduct(Base):
    """Finished goods from production."""

    __tablename__ = "final_products"

    final_product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    raw_material_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    inventory_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    production_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    expiration_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    inventory_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    final_product_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    total_cost: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    history: Mapped[list["FinalHistory"]] = relationship(back_populates="final_product")
    waste_records: Mapped[list["Waste"]] = relationship(
        back_populates="final_product",
        foreign_keys="Waste.final_product_id",
    )


class FinalHistory(Base):
    """Movement log for final products."""

    __tablename__ = "final_history"

    log_final_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    final_product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("final_products.final_product_id"),
        nullable=False,
    )
    exit_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    current_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    previous_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    final_product: Mapped["FinalProduct"] = relationship(back_populates="history")


class Waste(Base):
    """Waste from intermediary or final production."""

    __tablename__ = "waste"
    __table_args__ = (
        CheckConstraint(
            "(intermediary_product_id IS NOT NULL AND final_product_id IS NULL) OR "
            "(intermediary_product_id IS NULL AND final_product_id IS NOT NULL)",
            name="ck_waste_xor_source",
        ),
    )

    waste_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    intermediary_product_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("intermediary_products.intermediary_product_id"),
        nullable=True,
    )
    final_product_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("final_products.final_product_id"),
        nullable=True,
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)

    intermediary_product: Mapped["IntermediaryProduct | None"] = relationship(
        back_populates="waste_records",
        foreign_keys=[intermediary_product_id],
    )
    final_product: Mapped["FinalProduct | None"] = relationship(
        back_populates="waste_records",
        foreign_keys=[final_product_id],
    )
