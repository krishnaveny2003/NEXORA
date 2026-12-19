from datetime import datetime
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    skip: int
    limit: int


class IntermediaryProductCreate(BaseModel):
    raw_material_id: UUID
    inventory_id: UUID
    production_date: datetime | None = None
    expiration_date: datetime | None = None
    inventory_quantity: float = Field(..., ge=0)
    intermediary_product_quantity: float = Field(..., ge=0)
    unit_cost: float = Field(..., ge=0)
    total_cost: float = Field(..., ge=0)


class IntermediaryProductUpdate(BaseModel):
    raw_material_id: UUID | None = None
    inventory_id: UUID | None = None
    production_date: datetime | None = None
    expiration_date: datetime | None = None
    inventory_quantity: float | None = Field(default=None, ge=0)
    intermediary_product_quantity: float | None = Field(default=None, ge=0)
    unit_cost: float | None = Field(default=None, ge=0)
    total_cost: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def at_least_one_field(self):
        """Require at least one field on update."""
        if not self.model_dump(exclude_unset=True):
            raise ValueError("At least one field must be provided for update")
        return self


class IntermediaryProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    intermediary_product_id: UUID
    raw_material_id: UUID
    inventory_id: UUID
    production_date: datetime | None = None
    expiration_date: datetime | None = None
    inventory_quantity: float
    intermediary_product_quantity: float = Field(..., ge=0)
    unit_cost: float = Field(..., ge=0)
    total_cost: float = Field(..., ge=0)
    created_at: datetime


class FinalProductCreate(BaseModel):
    raw_material_id: UUID
    inventory_id: UUID
    production_date: datetime | None = None
    expiration_date: datetime | None = None
    inventory_quantity: float = Field(..., ge=0)
    final_product_quantity: float = Field(..., ge=0)
    unit_cost: float = Field(..., ge=0)
    total_cost: float = Field(..., ge=0)


class FinalProductUpdate(BaseModel):
    raw_material_id: UUID | None = None
    inventory_id: UUID | None = None
    production_date: datetime | None = None
    expiration_date: datetime | None = None
    inventory_quantity: float | None = Field(default=None, ge=0)
    final_product_quantity: float | None = Field(default=None, ge=0)
    unit_cost: float | None = Field(default=None, ge=0)
    total_cost: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def at_least_one_field(self):
        """Require at least one field on update."""
        if not self.model_dump(exclude_unset=True):
            raise ValueError("At least one field must be provided for update")
        return self


class FinalProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    final_product_id: UUID
    raw_material_id: UUID
    inventory_id: UUID
    production_date: datetime | None = None
    expiration_date: datetime | None = None
    inventory_quantity: float
    final_product_quantity: float = Field(..., ge=0)
    unit_cost: float = Field(..., ge=0)
    total_cost: float = Field(..., ge=0)
    created_at: datetime


class FinalProductConsumeRequest(BaseModel):
    quantity: float = Field(..., gt=0)
    reference_id: UUID | None = None
    reference_type: str | None = None


class FinalProductRestoreRequest(BaseModel):
    quantity: float = Field(..., gt=0)


class FinalHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    log_final_id: UUID
    final_product_id: UUID
    exit_quantity: float
    previous_quantity: float
    current_quantity: float
    occurred_at: datetime


class WasteCreate(BaseModel):
    intermediary_product_id: UUID | None = None
    final_product_id: UUID | None = None
    quantity: float = Field(..., ge=0)
    price: float = Field(..., ge=0)

    @model_validator(mode="after")
    def require_waste_link(self):
        """At least one of intermediary_product_id or final_product_id must be set."""
        if self.intermediary_product_id is None and self.final_product_id is None:
            raise ValueError("intermediary_product_id or final_product_id is required")
        return self


class WasteUpdate(BaseModel):
    intermediary_product_id: UUID | None = None
    final_product_id: UUID | None = None
    quantity: float | None = Field(default=None, ge=0)
    price: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def at_least_one_field(self):
        """Require at least one field on update."""
        if not self.model_dump(exclude_unset=True):
            raise ValueError("At least one field must be provided for update")
        return self


class WasteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    waste_id: UUID
    intermediary_product_id: UUID | None = None
    final_product_id: UUID | None = None
    quantity: float = Field(..., ge=0)
    price: float = Field(..., ge=0)
