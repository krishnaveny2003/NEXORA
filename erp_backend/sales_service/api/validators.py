from uuid import UUID

from sqlalchemy import or_
from sqlalchemy.orm import Session

from models import orm


def find_duplicate_product(
    db: Session,
    product_name: str,
    sku: str,
    *,
    exclude_id: UUID | None = None,
) -> orm.Product | None:
    """Return an existing product if name or sku is already used by another row."""
    query = db.query(orm.Product).filter(
        or_(
            orm.Product.product_name == product_name,
            orm.Product.sku == sku,
        )
    )
    if exclude_id is not None:
        query = query.filter(orm.Product.product_id != exclude_id)
    return query.first()
