from datetime import datetime
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from models.orm import OutboxStatus, PurchaseStatus

T = TypeVar("T")


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    skip: int
    limit: int


# ---------------------------------------------------------------------------
# Raw Material
# ---------------------------------------------------------------------------

class RawMaterialBase(BaseModel):
    raw_material_label: str = Field(..., max_length=255)
    raw_material_name: str = Field(..., max_length=255)
    expiration_date: datetime | None = None


class RawMaterialCreate(RawMaterialBase):
    pass


class RawMaterialUpdate(BaseModel):
    raw_material_label: str | None = Field(default=None, max_length=255)
    raw_material_name: str | None = Field(default=None, max_length=255)
    expiration_date: datetime | None = None

    @model_validator(mode="after")
    def at_least_one_field(self):
        if not self.model_dump(exclude_unset=True):
            raise ValueError("At least one field must be provided for update")
        return self


class RawMaterialResponse(RawMaterialBase):
    model_config = ConfigDict(from_attributes=True)

    raw_material_id: UUID
    barcode: str
    expiration_date: datetime | None = None


# ---------------------------------------------------------------------------
# Provider
# ---------------------------------------------------------------------------

class ProviderBase(BaseModel):
    first_name: str = Field(..., max_length=255)
    last_name: str = Field(..., max_length=255)
    company_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)
    address: str | None = Field(default=None, max_length=500)
    vat_number: str | None = Field(default=None, max_length=50)
    iban: str | None = Field(default=None, max_length=50)


class ProviderCreate(ProviderBase):
    pass


class ProviderUpdate(BaseModel):
    first_name: str | None = Field(default=None, max_length=255)
    last_name: str | None = Field(default=None, max_length=255)
    company_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)
    address: str | None = Field(default=None, max_length=500)
    vat_number: str | None = Field(default=None, max_length=50)
    iban: str | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def at_least_one_field(self):
        if not self.model_dump(exclude_unset=True):
            raise ValueError("At least one field must be provided for update")
        return self


class ProviderResponse(ProviderBase):
    model_config = ConfigDict(from_attributes=True)

    provider_id: UUID


# ---------------------------------------------------------------------------
# Purchaser
# ---------------------------------------------------------------------------

class PurchaserBase(BaseModel):
    first_name: str = Field(..., max_length=255)
    last_name: str = Field(..., max_length=255)


class PurchaserCreate(PurchaserBase):
    pass


class PurchaserUpdate(BaseModel):
    first_name: str | None = Field(default=None, max_length=255)
    last_name: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def at_least_one_field(self):
        if not self.model_dump(exclude_unset=True):
            raise ValueError("At least one field must be provided for update")
        return self


class PurchaserResponse(PurchaserBase):
    model_config = ConfigDict(from_attributes=True)

    purchaser_id: UUID


# ---------------------------------------------------------------------------
# Purchasing
# ---------------------------------------------------------------------------

class PurchasingBase(BaseModel):
    raw_material_id: UUID
    provider_id: UUID
    quantity: float = Field(..., gt=0)
    unit_price: float = Field(..., ge=0)
    notes: str | None = Field(default=None, max_length=1000)
    expiration_date: datetime | None = None


class PurchasingCreate(PurchasingBase):
    purchaser_id: UUID


class PurchasingUpdate(BaseModel):
    raw_material_id: UUID | None = None
    provider_id: UUID | None = None
    quantity: float | None = Field(default=None, gt=0)
    unit_price: float | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=1000)
    expiration_date: datetime | None = None

    @model_validator(mode="after")
    def at_least_one_field(self):
        if not self.model_dump(exclude_unset=True):
            raise ValueError("At least one field must be provided for update")
        return self


class PurchasingStatusUpdate(BaseModel):
    status: PurchaseStatus


class InventoryNotificationSummary(BaseModel):
    notification_id: UUID
    status: str
    message: str | None = None


class InternalInventoryLinkUpdate(BaseModel):
    notification_status: str = Field(..., min_length=1, max_length=64)
    inventory_id: UUID | None = None


class PurchasingResponse(PurchasingBase):
    model_config = ConfigDict(from_attributes=True)

    operation_id: UUID
    status: PurchaseStatus
    created_at: datetime
    updated_at: datetime
    total_price: float = 0.0
    inventory_notification_id: UUID | None = None
    inventory_notification_status: str | None = None
    inventory_id: UUID | None = None
    purchaser_id: UUID | None = None
    purchaser_name: str | None = None
    created_by: str | None = None
    inventory_notification: InventoryNotificationSummary | None = None

    @model_validator(mode="after")
    def compute_total(self):
        self.total_price = round(self.quantity * self.unit_price, 2)
        if self.inventory_notification_id is not None:
            self.inventory_notification = InventoryNotificationSummary(
                notification_id=self.inventory_notification_id,
                status=self.inventory_notification_status or "pending_validation",
                message="Awaiting inventory validation"
                if (self.inventory_notification_status or "pending_validation") == "pending_validation"
                else None,
            )
        return self


# ---------------------------------------------------------------------------
# Integration outbox
# ---------------------------------------------------------------------------

class OutboxResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    outbox_id: UUID
    event_type: str
    aggregate_id: UUID
    payload: dict
    status: OutboxStatus
    attempts: int
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime
    next_retry_at: datetime | None = None


# ---------------------------------------------------------------------------
# Stats / Summary
# ---------------------------------------------------------------------------

class PurchaseStats(BaseModel):
    total_operations: int
    total_spent: float
    total_quantity: float
    by_status: dict[str, int]
    top_provider_id: UUID | None = None
    top_raw_material_id: UUID | None = None
