from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from api.helpers import (
    get_latest_product_price,
    get_product_or_404,
    get_sale_or_404,
    resolve_total_price,
    sale_to_response,
)
from core.rbac import require_sales_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas
from models.orm import SaleStatus
from services.production_client import consume_final_product, restore_final_product

router = APIRouter(prefix="/sales", tags=["sales"])
logger = get_logger(__name__)


@router.get(
    "/info",
    response_model=schemas.SalesInfoResponse,
    operation_id="GetSalesInfo",
)
def get_sales_info(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Return aggregated sales metrics and per-product breakdown (recorded sales only)."""
    recorded = orm.SaleOperation.status == SaleStatus.recorded
    totals = db.query(
        func.coalesce(func.sum(orm.SaleOperation.total_price), 0),
        func.coalesce(func.sum(orm.SaleOperation.quantity), 0),
        func.count(orm.SaleOperation.operation_id),
    ).filter(recorded).one()

    total_sales_amount = float(totals[0])
    total_quantity_sold = float(totals[1])
    sale_count = int(totals[2])

    per_product = (
        db.query(
            orm.Product.product_id,
            orm.Product.product_name,
            orm.Product.sku,
            func.coalesce(func.sum(orm.SaleOperation.quantity), 0),
            func.coalesce(func.sum(orm.SaleOperation.total_price), 0),
            func.count(orm.SaleOperation.operation_id),
        )
        .outerjoin(
            orm.SaleOperation,
            (orm.SaleOperation.product_id == orm.Product.product_id) & recorded,
        )
        .group_by(
            orm.Product.product_id,
            orm.Product.product_name,
            orm.Product.sku,
        )
        .all()
    )

    products_breakdown: list[schemas.ProductSalesBreakdown] = []
    for row in per_product:
        product_id, name, sku, qty, amount, count = row
        latest = get_latest_product_price(db, product_id)
        products_breakdown.append(
            schemas.ProductSalesBreakdown(
                product_id=product_id,
                product_name=name,
                sku=sku,
                unit_price=latest.price if latest else None,
                currency=latest.currency if latest else None,
                quantity_sold=float(qty),
                total_sales_amount=float(amount),
                sale_count=int(count),
            )
        )

    logger.debug(
        "Sales info: amount=%s quantity=%s count=%s",
        total_sales_amount,
        total_quantity_sold,
        sale_count,
    )
    return schemas.SalesInfoResponse(
        total_sales_amount=total_sales_amount,
        total_quantity_sold=total_quantity_sold,
        sale_count=sale_count,
        products=products_breakdown,
    )


@router.get(
    "",
    response_model=schemas.SaleListResponse,
    operation_id="GetAllSales",
)
def get_all_sales(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Return sale operations with product details and pagination metadata."""
    total = db.query(orm.SaleOperation).count()
    sales = (
        db.query(orm.SaleOperation)
        .options(joinedload(orm.SaleOperation.product))
        .order_by(orm.SaleOperation.operation_date.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    logger.debug("Listed %s sales (skip=%s limit=%s total=%s)", len(sales), skip, limit, total)
    return schemas.SaleListResponse(
        items=[sale_to_response(sale) for sale in sales],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post(
    "",
    response_model=schemas.SaleResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="CreateNewSales",
)
def create_new_sales(
    payload: schemas.SaleCreate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Record a new sale for a product; consume linked final-product stock when set."""
    product = (
        db.query(orm.Product).filter(orm.Product.product_id == payload.product_id).first()
    )
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Product not found",
        )

    total_price = resolve_total_price(
        payload.quantity, payload.price, payload.total_price
    )

    sale = orm.SaleOperation(
        product_id=payload.product_id,
        quantity=payload.quantity,
        price=payload.price,
        total_price=total_price,
        operation_date=payload.operation_date,
        status=SaleStatus.recorded,
    )
    db.add(sale)
    db.flush()

    if product.final_product_id is not None:
        try:
            consume_final_product(
                final_product_id=product.final_product_id,
                quantity=payload.quantity,
                reference_id=sale.operation_id,
            )
        except httpx.HTTPStatusError as exc:
            db.rollback()
            detail = "Failed to consume final product stock"
            try:
                detail = exc.response.json().get("detail", detail)
            except Exception:
                pass
            logger.warning(
                "Final product consume failed for sale %s: %s",
                sale.operation_id,
                detail,
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=detail,
            ) from exc
        except Exception as exc:
            db.rollback()
            logger.warning("Final product consume call failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Failed to consume final product stock",
            ) from exc

    db.commit()
    db.refresh(sale)
    sale.product = product

    logger.info("Created sale: %s product=%s", sale.operation_id, payload.product_id)
    return sale_to_response(sale)


@router.get(
    "/{operation_id}",
    response_model=schemas.SaleResponse,
    operation_id="GetSaleByID",
)
def get_sale_by_id(
    operation_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Return a single sale operation with product details."""
    return sale_to_response(get_sale_or_404(db, operation_id))


@router.post(
    "/{operation_id}/void",
    response_model=schemas.VoidSaleResponse,
    operation_id="VoidSale",
)
def void_sale(
    operation_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Void a recorded sale and restore linked final-product stock when applicable."""
    sale = get_sale_or_404(db, operation_id)
    if sale.status == SaleStatus.voided:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sale is already voided",
        )

    product = sale.product
    if product is not None and product.final_product_id is not None:
        try:
            restore_final_product(
                final_product_id=product.final_product_id,
                quantity=sale.quantity,
            )
        except httpx.HTTPStatusError as exc:
            detail = "Failed to restore final product stock"
            try:
                detail = exc.response.json().get("detail", detail)
            except Exception:
                pass
            logger.warning(
                "Final product restore failed for sale %s: %s",
                operation_id,
                detail,
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=detail,
            ) from exc
        except Exception as exc:
            logger.warning("Final product restore call failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Failed to restore final product stock",
            ) from exc

    sale.status = SaleStatus.voided
    db.commit()
    db.refresh(sale)

    logger.info("Voided sale: %s", operation_id)
    return schemas.VoidSaleResponse(
        operation_id=sale.operation_id,
        status=SaleStatus.voided,
        product_id=sale.product_id,
        quantity=sale.quantity,
    )


@router.put(
    "/{operation_id}",
    response_model=schemas.SaleResponse,
    operation_id="EditSales",
)
def edit_sales(
    operation_id: UUID,
    payload: schemas.SaleUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Update fields on an existing sale operation."""
    sale = get_sale_or_404(db, operation_id)
    if sale.status == SaleStatus.voided:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot edit a voided sale",
        )

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields provided for update",
        )

    if "product_id" in updates:
        get_product_or_404(db, updates["product_id"])

    for field, value in updates.items():
        setattr(sale, field, value)

    if any(k in updates for k in ("quantity", "price", "total_price")):
        explicit_total = updates.get("total_price")
        sale.total_price = resolve_total_price(
            sale.quantity,
            sale.price,
            explicit_total if "total_price" in updates else None,
        )

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Sale update conflict",
        ) from exc

    db.refresh(sale)
    if sale.product is None:
        sale = get_sale_or_404(db, operation_id)

    logger.info("Updated sale: %s", operation_id)
    return sale_to_response(sale)


@router.delete(
    "/{operation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeleteSale",
)
def delete_sale(
    operation_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Hard-delete a voided sale only; recorded sales must be voided first."""
    sale = get_sale_or_404(db, operation_id)
    if sale.status != SaleStatus.voided:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a recorded sale; void it first",
        )
    db.delete(sale)
    db.commit()
    logger.info("Deleted voided sale: %s", operation_id)
