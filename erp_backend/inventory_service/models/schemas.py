from datetime import datetime
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, model_validator

from models.orm import InventoryNotificationStatus, InventoryStatus

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    skip: int
    limit: int


class InventoryCreate(BaseModel):
    raw_material_id: UUID
    quantity: float = Field(..., gt=0)
    entry_date: datetime | None = None
    exit_date: datetime | None = None
    expiration_date: datetime | None = None
    status: InventoryStatus | None = None


class InventoryUpdate(BaseModel):
    raw_material_id: UUID | None = None
    quantity: float | None = Field(default=None, gt=0)
    entry_date: datetime | None = None
    exit_date: datetime | None = None
    expiration_date: datetime | None = None
    status: InventoryStatus | None = None

    @model_validator(mode="after")
    def at_least_one_field(self):
        """Require at least one field on update."""
        if not self.model_dump(exclude_unset=True):
            raise ValueError("At least one field must be provided for update")
        return self


class InventoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    raw_material_id: UUID
    entry_date: datetime | None
    exit_date: datetime | None
    expiration_date: datetime | None
    quantity: float
    source_purchase_operation_id: UUID | None = None
    status: InventoryStatus


class PaginatedInventoryResponse(PaginatedResponse[InventoryResponse]):
    pass


class InventoryHistoryCreate(BaseModel):
    inventory_id: UUID
    exit_quantity: float
    current_quantity: float
    previous_quantity: float
    occurred_at: datetime
    reference_type: str | None = Field(default=None, max_length=64)
    reference_id: UUID | None = None


class InventoryHistoryUpdate(BaseModel):
    inventory_id: UUID | None = None
    exit_quantity: float | None = None
    current_quantity: float | None = None
    previous_quantity: float | None = None
    occurred_at: datetime | None = None
    reference_type: str | None = Field(default=None, max_length=64)
    reference_id: UUID | None = None

    @model_validator(mode="after")
    def at_least_one_field(self):
        """Require at least one field on update."""
        if not self.model_dump(exclude_unset=True):
            raise ValueError("At least one field must be provided for update")
        return self


class InventoryHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    log_inventory_id: UUID
    inventory_id: UUID
    exit_quantity: float
    current_quantity: float
    previous_quantity: float
    occurred_at: datetime
    reference_type: str | None = None
    reference_id: UUID | None = None


class PaginatedInventoryHistoryResponse(PaginatedResponse[InventoryHistoryResponse]):
    pass


class InternalNotificationCreate(BaseModel):
    purchase_operation_id: UUID
    raw_material_id: UUID = Field(
        validation_alias=AliasChoices("raw_material_id", "raw_material"),
    )
    quantity_claimed: float = Field(..., gt=0)
    provider_id: UUID | None = None
    unit_price: float | None = None
    purchase_notes: str | None = None
    expiration_date: datetime | None = None
    received_at: datetime


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    notification_id: UUID
    purchase_operation_id: UUID
    raw_material_id: UUID
    quantity_claimed: float
    provider_id: UUID | None
    unit_price: float | None
    purchase_notes: str | None
    expiration_date: datetime | None
    received_at: datetime
    status: InventoryNotificationStatus
    validated_by_user_id: UUID | None
    validated_at: datetime | None
    rejection_reason: str | None
    inventory_id: UUID | None
    quantity_accepted: float | None
    created_at: datetime
    updated_at: datetime


class PaginatedNotificationResponse(PaginatedResponse[NotificationResponse]):
    pass


class InternalNotificationCreateResponse(BaseModel):
    notification_id: UUID
    status: InventoryNotificationStatus


class NotificationApproveRequest(BaseModel):
    quantity_accepted: float = Field(..., gt=0)
    entry_date: datetime | None = None
    expiration_date: datetime | None = None
    inventory_status: InventoryStatus = InventoryStatus.released


class NotificationRejectRequest(BaseModel):
    reason: str = Field(..., min_length=1, max_length=1000)


class ConsumeRequest(BaseModel):
    inventory_id: UUID
    quantity: float = Field(..., gt=0)
    reference_id: UUID
    reference_type: str = Field(..., max_length=100)


class ConsumeResponse(BaseModel):
    inventory_id: UUID
    previous_quantity: float
    consumed_quantity: float
    new_quantity: float
    log_inventory_id: UUID
