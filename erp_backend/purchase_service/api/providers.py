from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.validators import (
    find_duplicate_provider,
    find_provider_by_email,
    find_provider_by_vat,
)
from core.rbac import require_purchasing_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm, schemas

router = APIRouter(prefix="/providers", tags=["providers"])
logger = get_logger(__name__)


def _get_provider_or_404(db: Session, provider_id: UUID) -> orm.Provider:
    provider = db.query(orm.Provider).filter(orm.Provider.provider_id == provider_id).first()
    if provider is None:
        logger.warning("Provider not found: %s", provider_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provider not found")
    return provider


@router.get(
    "",
    response_model=schemas.PaginatedResponse[schemas.ProviderResponse],
    operation_id="GetAllProviders",
)
def get_all_providers(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Return providers ordered by last name with pagination."""
    q = (
        db.query(orm.Provider)
        .filter(orm.Provider.deleted_at.is_(None))
        .order_by(orm.Provider.last_name)
    )
    total = q.count()
    providers = q.offset(skip).limit(limit).all()
    logger.debug("Listed %s providers (skip=%s limit=%s total=%s)", len(providers), skip, limit, total)
    return schemas.PaginatedResponse(items=providers, total=total, skip=skip, limit=limit)


@router.get(
    "/search",
    response_model=list[schemas.ProviderResponse],
    operation_id="SearchProviders",
)
def search_providers(
    q: str = Query(..., min_length=1, description="Search by name, company, or email"),
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Search providers by first name, last name, company name, or email (case-insensitive)."""
    term = f"%{q.lower()}%"
    providers = (
        db.query(orm.Provider)
        .filter(
            orm.Provider.first_name.ilike(term)
            | orm.Provider.last_name.ilike(term)
            | orm.Provider.company_name.ilike(term)
            | orm.Provider.email.ilike(term)
        )
        .order_by(orm.Provider.last_name)
        .all()
    )
    logger.debug("Search '%s' returned %s providers", q, len(providers))
    return providers


@router.get(
    "/{provider_id}",
    response_model=schemas.ProviderResponse,
    operation_id="GetProviderByID",
)
def get_provider_by_id(
    provider_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Return a single provider by primary key."""
    provider = _get_provider_or_404(db, provider_id)
    logger.debug("Fetched provider: %s", provider_id)
    return provider


@router.post(
    "",
    response_model=schemas.ProviderResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="AddNewProvider",
)
def add_new_provider(
    payload: schemas.ProviderCreate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Create a new provider."""
    if find_duplicate_provider(db, payload.first_name, payload.last_name) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Provider name already exists")

    if payload.email and find_provider_by_email(db, payload.email) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Provider email already exists")

    if payload.vat_number and find_provider_by_vat(db, payload.vat_number) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="VAT number already exists")

    provider = orm.Provider(**payload.model_dump())
    db.add(provider)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        logger.warning("Duplicate provider on commit: %s %s", payload.first_name, payload.last_name)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Provider already exists") from exc
    db.refresh(provider)
    logger.info("Created provider: %s", provider.provider_id)
    return provider


@router.put(
    "/{provider_id}",
    response_model=schemas.ProviderResponse,
    operation_id="UpdateProvider",
)
def update_provider(
    provider_id: UUID,
    payload: schemas.ProviderUpdate,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Update an existing provider's fields."""
    provider = _get_provider_or_404(db, provider_id)
    updates = payload.model_dump(exclude_unset=True)

    new_first = updates.get("first_name", provider.first_name)
    new_last = updates.get("last_name", provider.last_name)
    if find_duplicate_provider(db, new_first, new_last, exclude_id=provider_id) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Provider name already exists")

    if updates.get("email") and find_provider_by_email(db, updates["email"], exclude_id=provider_id) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already in use")

    if updates.get("vat_number") and find_provider_by_vat(db, updates["vat_number"], exclude_id=provider_id) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="VAT number already in use")

    for field, value in updates.items():
        setattr(provider, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Provider already exists") from exc
    db.refresh(provider)
    logger.info("Updated provider: %s", provider_id)
    return provider


@router.delete(
    "/{provider_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    operation_id="DeleteProvider",
)
def delete_provider(
    provider_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Soft-delete a provider (keeps history for existing purchases)."""
    from datetime import datetime, timezone

    provider = _get_provider_or_404(db, provider_id)
    provider.is_active = False
    provider.deleted_at = datetime.now(timezone.utc)
    db.commit()
    logger.info("Soft-deleted provider: %s", provider_id)
