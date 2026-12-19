from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models import orm


def get_intermediary_product_or_404(
    db: Session, intermediary_product_id: UUID
) -> orm.IntermediaryProduct:
    """Load an intermediary product by primary key or raise 404."""
    row = (
        db.query(orm.IntermediaryProduct)
        .filter(orm.IntermediaryProduct.intermediary_product_id == intermediary_product_id)
        .first()
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Intermediary product not found",
        )
    return row


def get_final_product_or_404(db: Session, final_product_id: UUID) -> orm.FinalProduct:
    """Load a final product by primary key or raise 404."""
    row = (
        db.query(orm.FinalProduct)
        .filter(orm.FinalProduct.final_product_id == final_product_id)
        .first()
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final product not found",
        )
    return row


def get_waste_or_404(db: Session, waste_id: UUID) -> orm.Waste:
    """Load a waste record by primary key or raise 404."""
    row = db.query(orm.Waste).filter(orm.Waste.waste_id == waste_id).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Waste not found",
        )
    return row


def delete_intermediary_product_cascade(db: Session, product: orm.IntermediaryProduct) -> None:
    """Remove history and waste links, then delete the intermediary product."""
    product_id = product.intermediary_product_id
    db.query(orm.IntermediaryHistory).filter(
        orm.IntermediaryHistory.intermediary_product_id == product_id
    ).delete(synchronize_session=False)
    db.query(orm.Waste).filter(orm.Waste.intermediary_product_id == product_id).delete(
        synchronize_session=False
    )
    db.delete(product)


def delete_final_product_cascade(db: Session, product: orm.FinalProduct) -> None:
    """Remove history and waste links, then delete the final product."""
    product_id = product.final_product_id
    db.query(orm.FinalHistory).filter(
        orm.FinalHistory.final_product_id == product_id
    ).delete(synchronize_session=False)
    db.query(orm.Waste).filter(orm.Waste.final_product_id == product_id).delete(
        synchronize_session=False
    )
    db.delete(product)
