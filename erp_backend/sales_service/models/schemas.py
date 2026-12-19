from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from models.orm import SaleStatus


class ProductPriceBase(BaseModel):
    price: Decimal = Field(..., ge=0)
    currency: str = Field(..., min_length=3, max_length=8)


class ProductBase(BaseModel):
    product_name: str = Field(..., max_length=255)
    sku: str = Field(..., max_length=255)
    final_product_id: UUID | None = None


class ProductCreate(ProductBase):
    price: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=8)

    @model_validator(mode="after")
    def currency_required_with_price(self):
        """Require currency when an initial price is provided."""
        if self.price is not None and not self.currency:
            raise ValueError("currency is required when price is set")
        return self


class ProductUpdate(BaseModel):
    product_name: str | None = Field(default=None, max_length=255)
    sku: str | None = Field(default=None, max_length=255)
    final_product_id: UUID | None = None
    price: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=8)

    @model_validator(mode="after")
    def validate_update(self):
        """Require at least one field; currency required when setting price."""
        data = self.model_dump(exclude_unset=True)
        if not data:
            raise ValueError("At least one field must be provided for update")
        if data.get("price") is not None and not data.get("currency"):
            raise ValueError("currency is required when price is set")
        return self


class ProductPriceResponse(ProductPriceBase):
    model_config = ConfigDict(from_attributes=True)

    product_price_id: UUID
    product_id: UUID
    created_at: datetime


class ProductResponse(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    product_id: UUID
    latest_price: ProductPriceResponse | None = None


class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    total: int
    skip: int
    limit: int


class SaleCreate(BaseModel):
    product_id: UUID
    quantity: float = Field(..., gt=0)
    price: float = Field(..., ge=0)
    total_price: float | None = Field(default=None, ge=0)
    operation_date: datetime | None = None


class SaleUpdate(BaseModel):
    product_id: UUID | None = None
    quantity: float | None = Field(default=None, gt=0)
    price: float | None = Field(default=None, ge=0)
    total_price: float | None = Field(default=None, ge=0)
    operation_date: datetime | None = None

    @model_validator(mode="after")
    def at_least_one_field(self):
        """Require at least one field on update."""
        if not self.model_dump(exclude_unset=True):
            raise ValueError("At least one field must be provided for update")
        return self


class SaleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    operation_id: UUID
    product_id: UUID
    quantity: float
    price: float
    total_price: float
    operation_date: datetime
    status: SaleStatus
    product_name: str | None = None
    sku: str | None = None


class SaleListResponse(BaseModel):
    items: list[SaleResponse]
    total: int
    skip: int
    limit: int


class VoidSaleResponse(BaseModel):
    operation_id: UUID
    status: SaleStatus = SaleStatus.voided
    product_id: UUID
    quantity: float
    message: str = "Sale voided"


class ProductSalesBreakdown(BaseModel):
    product_id: UUID
    product_name: str
    sku: str
    unit_price: Decimal | None = None
    currency: str | None = None
    quantity_sold: float
    total_sales_amount: float
    sale_count: int


class SalesInfoResponse(BaseModel):
    total_sales_amount: float
    total_quantity_sold: float
    sale_count: int
    products: list[ProductSalesBreakdown]
