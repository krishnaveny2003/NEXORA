from uuid import UUID

from sqlalchemy import or_
from sqlalchemy.orm import Session

from models import orm


# ---------------------------------------------------------------------------
# Raw Material
# ---------------------------------------------------------------------------

def find_duplicate_raw_material(
    db: Session,
    label: str,
    name: str,
    exclude_id: UUID | None = None,
) -> orm.RawMaterial | None:
    """Return an existing row if label or name is already used by another record."""
    q = db.query(orm.RawMaterial).filter(
        or_(
            orm.RawMaterial.raw_material_label == label,
            orm.RawMaterial.raw_material_name == name,
        )
    )
    if exclude_id is not None:
        q = q.filter(orm.RawMaterial.raw_material_id != exclude_id)
    return q.first()


# ---------------------------------------------------------------------------
# Provider
# ---------------------------------------------------------------------------

def find_duplicate_provider(
    db: Session,
    first_name: str,
    last_name: str,
    exclude_id: UUID | None = None,
) -> orm.Provider | None:
    """Return an existing row if the first+last name pair is already used."""
    q = db.query(orm.Provider).filter(
        orm.Provider.first_name == first_name,
        orm.Provider.last_name == last_name,
    )
    if exclude_id is not None:
        q = q.filter(orm.Provider.provider_id != exclude_id)
    return q.first()


def find_provider_by_email(
    db: Session,
    email: str,
    exclude_id: UUID | None = None,
) -> orm.Provider | None:
    """Return an existing row if the email is already used by another provider."""
    q = db.query(orm.Provider).filter(orm.Provider.email == email)
    if exclude_id is not None:
        q = q.filter(orm.Provider.provider_id != exclude_id)
    return q.first()


def find_provider_by_vat(
    db: Session,
    vat_number: str,
    exclude_id: UUID | None = None,
) -> orm.Provider | None:
    """Return an existing row if the VAT number is already used."""
    q = db.query(orm.Provider).filter(orm.Provider.vat_number == vat_number)
    if exclude_id is not None:
        q = q.filter(orm.Provider.provider_id != exclude_id)
    return q.first()


# ---------------------------------------------------------------------------
# Purchaser
# ---------------------------------------------------------------------------

def find_duplicate_purchaser(
    db: Session,
    first_name: str,
    last_name: str,
    exclude_id: UUID | None = None,
) -> orm.Purchaser | None:
    """Return an existing row if the first+last name pair is already used."""
    q = db.query(orm.Purchaser).filter(
        orm.Purchaser.first_name == first_name,
        orm.Purchaser.last_name == last_name,
    )
    if exclude_id is not None:
        q = q.filter(orm.Purchaser.purchaser_id != exclude_id)
    return q.first()
