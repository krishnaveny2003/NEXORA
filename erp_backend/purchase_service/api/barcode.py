import re

from sqlalchemy.orm import Session

from models import orm

_MAX_BARCODE_LEN = 80
_NAME_PART_MAX = 48


def barcode_from_raw_material_name(raw_material_name: str) -> str:
    """
    Derive a barcode string from the raw material name.

    Normalizes to uppercase alphanumeric so the value is suitable for
    standard linear barcode encodings (e.g. Code128).
    """
    cleaned = re.sub(r"[^A-Za-z0-9]+", "", (raw_material_name or "").strip().upper())
    if not cleaned:
        cleaned = "MATERIAL"
    return cleaned[:_NAME_PART_MAX]


def _barcode_taken(db: Session, barcode: str, exclude_id=None) -> bool:
    """Return True if another raw material already uses this barcode."""
    query = db.query(orm.RawMaterial).filter(orm.RawMaterial.barcode == barcode)
    if exclude_id is not None:
        query = query.filter(orm.RawMaterial.raw_material_id != exclude_id)
    return query.first() is not None


def generate_unique_barcode(
    db: Session,
    raw_material_name: str,
    *,
    exclude_id=None,
) -> str:
    """
    Build a unique barcode from raw_material_name, appending a numeric suffix
    when the base value is already assigned to another row.
    """
    base = barcode_from_raw_material_name(raw_material_name)
    candidate = base
    suffix = 2
    while _barcode_taken(db, candidate, exclude_id):
        suffix_str = str(suffix)
        trimmed = base[: _MAX_BARCODE_LEN - len(suffix_str) - 1]
        candidate = f"{trimmed}-{suffix_str}"
        suffix += 1
    return candidate[:_MAX_BARCODE_LEN]
