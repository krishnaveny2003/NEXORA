from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.barcode import generate_unique_barcode
from api.validators import find_duplicate_raw_material
from core.rbac import require_get_all_raw_material_access, require_purchasing_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas

router = APIRouter(prefix="/raw-materials", tags=["raw-materials"])
logger = get_logger(__name__)


def _get_raw_material_or_404(db: Session, raw_material_id: UUID) -> orm.RawMaterial:
    material = db.query(orm.RawMaterial).filter(orm.RawMaterial.raw_material_id == raw_material_id).first()
    if material is None:
        logger.warning("Raw material not found: %s", raw_material_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Raw material not found")
    return material


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.RawMaterialResponse],
    operation_id="GetAllRawMaterials",
)
def get_all_raw_materials(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_get_all_raw_material_access),
):
    """Return raw materials ordered by label with pagination."""
    q = (
        db.query(orm.RawMaterial)
        .filter(orm.RawMaterial.deleted_at.is_(None))
        .order_by(orm.RawMaterial.raw_material_label)
    )
    total = q.count()
    materials = q.offset(skip).limit(limit).all()
    logger.debug("Listed %s raw materials (skip=%s limit=%s total=%s)", len(materials), skip, limit, total)
    return schemas.PaginatedResponse(items=materials, total=total, skip=skip, limit=limit)


@router.get(
    "/search",
    response_model=list[schemas.RawMaterialResponse],
    operation_id="SearchRawMaterials",
)
def search_raw_materials(
    q: str = Query(..., min_length=1, description="Search by label or name"),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_get_all_raw_material_access),
):
    """Search raw materials by label or name (case-insensitive)."""
    term = f"%{q.lower()}%"
    materials = (
        db.query(orm.RawMaterial)
        .filter(
            orm.RawMaterial.raw_material_label.ilike(term)
            | orm.RawMaterial.raw_material_name.ilike(term)
        )
        .order_by(orm.RawMaterial.raw_material_label)
        .all()
    )
    logger.debug("Search '%s' returned %s raw materials", q, len(materials))
    return materials


@router.get(
    "/{raw_material_id}",
    response_model=schemas.RawMaterialResponse,
    operation_id="GetRawMaterialByID",
)
def get_raw_material_by_id(
    raw_material_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Return a single raw material by primary key."""
    material = _get_raw_material_or_404(db, raw_material_id)
    logger.debug("Fetched raw material: %s", raw_material_id)
    return material


@router.post(
    "",
    response_model=schemas.RawMaterialResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="AddNewRawMaterial",
)
def add_new_raw_material(
    payload: schemas.RawMaterialCreate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Create a new raw material in the catalog."""
    if find_duplicate_raw_material(db, payload.raw_material_label, payload.raw_material_name) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Raw material label or name already exists")

    barcode = generate_unique_barcode(db, payload.raw_material_name)
    material = orm.RawMaterial(
        raw_material_label=payload.raw_material_label,
        raw_material_name=payload.raw_material_name,
        barcode=barcode,
        expiration_date=payload.expiration_date,
    )
    db.add(material)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        logger.warning("Duplicate raw material: %s / %s", payload.raw_material_label, payload.raw_material_name)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Raw material label or name already exists") from exc
    db.refresh(material)
    logger.info("Created raw material: %s", material.raw_material_id)
    return material


@router.put(
    "/{raw_material_id}",
    response_model=schemas.RawMaterialResponse,
    operation_id="UpdateRawMaterial",
)
def update_raw_material(
    raw_material_id: UUID,
    payload: schemas.RawMaterialUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Update a raw material's label, name, or expiration date."""
    material = _get_raw_material_or_404(db, raw_material_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No fields provided for update")

    new_label = updates.get("raw_material_label", material.raw_material_label)
    new_name = updates.get("raw_material_name", material.raw_material_name)
    if find_duplicate_raw_material(db, new_label, new_name, exclude_id=raw_material_id) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Raw material label or name already exists")

    name_changed = (
        "raw_material_name" in updates
        and updates["raw_material_name"] != material.raw_material_name
    )

    for field, value in updates.items():
        setattr(material, field, value)

    if name_changed:
        material.barcode = generate_unique_barcode(
            db,
            material.raw_material_name,
            exclude_id=raw_material_id,
        )

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Raw material already exists") from exc
    db.refresh(material)
    logger.info("Updated raw material: %s", raw_material_id)
    return material


@router.delete(
    "/{raw_material_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeleteRawMaterial",
)
def delete_raw_material(
    raw_material_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Soft-delete a raw material (keeps history for existing purchases)."""
    from datetime import datetime, timezone

    material = _get_raw_material_or_404(db, raw_material_id)
    material.is_active = False
    material.deleted_at = datetime.now(timezone.utc)
    db.commit()
    logger.info("Soft-deleted raw material: %s", raw_material_id)
