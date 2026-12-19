from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.helpers import get_product_or_404, product_to_response
from api.validators import find_duplicate_product
from core.rbac import require_sales_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas

router = APIRouter(prefix="/products", tags=["products"])
logger = get_logger(__name__)


@router.get(
    "",
    response_model=schemas.ProductListResponse,
    operation_id="GetAllProducts",
)
def get_all_products(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Return products with their latest catalog price and pagination metadata."""
    q = db.query(orm.Product).filter(orm.Product.deleted_at.is_(None))
    total = q.count()
    products = (
        q.order_by(orm.Product.product_name)
        .offset(skip)
        .limit(limit)
        .all()
    )
    logger.debug("Listed %s products (skip=%s limit=%s total=%s)", len(products), skip, limit, total)
    return schemas.ProductListResponse(
        items=[product_to_response(db, product) for product in products],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{product_id}",
    response_model=schemas.ProductResponse,
    operation_id="GetProductByID",
)
def get_product_by_id(
    product_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Return a single product by primary key."""
    product = db.query(orm.Product).filter(orm.Product.product_id == product_id).first()
    if product is None:
        logger.warning("Product not found: %s", product_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    logger.debug("Fetched product: %s", product_id)
    return product_to_response(db, product)


@router.post(
    "",
    response_model=schemas.ProductResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="CreateNewProduct",
)
def create_new_product(
    payload: schemas.ProductCreate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Create a product and optionally set an initial catalog price."""
    duplicate = find_duplicate_product(db, payload.product_name, payload.sku)
    if duplicate is not None:
        logger.warning(
            "Duplicate product: name=%s sku=%s",
            payload.product_name,
            payload.sku,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product name or sku already exists",
        )

    product = orm.Product(
        product_name=payload.product_name,
        sku=payload.sku,
        final_product_id=payload.final_product_id,
    )
    db.add(product)
    try:
        db.flush()
        if payload.price is not None:
            db.add(
                orm.ProductPrice(
                    product_id=product.product_id,
                    price=payload.price,
                    currency=payload.currency or "USD",
                )
            )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product name or sku already exists",
        ) from exc

    db.refresh(product)
    logger.info("Created product: %s", product.product_id)
    return product_to_response(db, product)


@router.put(
    "/{product_id}",
    response_model=schemas.ProductResponse,
    operation_id="EditProduct",
)
def edit_product(
    product_id: UUID,
    payload: schemas.ProductUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Update product name/sku/final_product link and optionally append a new catalog price."""
    product = get_product_or_404(db, product_id)
    updates = payload.model_dump(exclude_unset=True)
    price = updates.pop("price", None)
    currency = updates.pop("currency", None)

    if updates:
        new_name = updates.get("product_name", product.product_name)
        new_sku = updates.get("sku", product.sku)
        if find_duplicate_product(
            db, new_name, new_sku, exclude_id=product_id
        ) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Product name or sku already exists",
            )
        for field, value in updates.items():
            setattr(product, field, value)

    if price is not None:
        db.add(
            orm.ProductPrice(
                product_id=product.product_id,
                price=price,
                currency=currency or "USD",
            )
        )

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product name or sku already exists",
        ) from exc

    db.refresh(product)
    logger.info("Updated product: %s", product_id)
    return product_to_response(db, product)


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeleteProduct",
)
def delete_product(
    product_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Soft-delete a product (keeps history for existing sales)."""
    from datetime import datetime, timezone

    product = get_product_or_404(db, product_id)
    product.is_active = False
    product.deleted_at = datetime.now(timezone.utc)
    db.commit()
    logger.info("Soft-deleted product: %s", product_id)
