from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from models import orm, schemas


def get_latest_product_price(
    db: Session, product_id
) -> orm.ProductPrice | None:
    """Return the most recently added price row for a product."""
    return (
        db.query(orm.ProductPrice)
        .filter(orm.ProductPrice.product_id == product_id)
        .order_by(
            orm.ProductPrice.created_at.desc(),
            orm.ProductPrice.product_price_id.desc(),
        )
        .first()
    )


def product_to_response(db: Session, product: orm.Product) -> schemas.ProductResponse:
    """Map a product ORM row to API response with latest catalog price."""
    latest = get_latest_product_price(db, product.product_id)
    latest_schema = (
        schemas.ProductPriceResponse.model_validate(latest) if latest else None
    )
    return schemas.ProductResponse(
        product_id=product.product_id,
        product_name=product.product_name,
        sku=product.sku,
        final_product_id=product.final_product_id,
        latest_price=latest_schema,
    )


def sale_to_response(sale: orm.SaleOperation) -> schemas.SaleResponse:
    """Map a sale ORM row to API response with optional product labels."""
    product = sale.product
    return schemas.SaleResponse(
        operation_id=sale.operation_id,
        product_id=sale.product_id,
        quantity=sale.quantity,
        price=sale.price,
        total_price=sale.total_price,
        operation_date=sale.operation_date,
        status=sale.status,
        product_name=product.product_name if product else None,
        sku=product.sku if product else None,
    )


def resolve_total_price(quantity: float, unit_price: float, total_price: float | None) -> float:
    """Use provided total or derive quantity × unit price."""
    if total_price is not None:
        return total_price
    return round(float(quantity) * float(unit_price), 2)


def get_product_or_404(db: Session, product_id: UUID) -> orm.Product:
    """Load a product by id or raise 404."""
    product = db.query(orm.Product).filter(orm.Product.product_id == product_id).first()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    return product


def get_sale_or_404(db: Session, operation_id: UUID) -> orm.SaleOperation:
    """Load a sale with product details or raise 404."""
    sale = (
        db.query(orm.SaleOperation)
        .options(joinedload(orm.SaleOperation.product))
        .filter(orm.SaleOperation.operation_id == operation_id)
        .first()
    )
    if sale is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sale operation not found",
        )
    return sale
