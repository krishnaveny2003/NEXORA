"""Shared fixtures: in-memory SQLite DB, test app, JWT helpers."""

import os
from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

# Set test env before application modules read settings or create engines.
os.environ["JWT_SECRET"] = "test-jwt-secret"
os.environ["JWT_ALGORITHM"] = "HS256"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from api.router import api_router  # noqa: E402
from config import get_settings  # noqa: E402
from db.base import Base  # noqa: E402
from db.session import get_db  # noqa: E402
from models import orm  # noqa: E402
from models.auth_enums import Department, Role  # noqa: E402

get_settings.cache_clear()

TEST_USER_ID = UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890")
PURCHASED_BY_USER_ID = UUID("b2c3d4e5-f6a7-8901-bcde-f23456789012")
TEST_USER_FIRST_NAME = "Test"
TEST_USER_LAST_NAME = "User"
TEST_USER_DISPLAY_NAME = f"{TEST_USER_FIRST_NAME} {TEST_USER_LAST_NAME}"
PURCHASER_FIRST_NAME = "Purchaser"
PURCHASER_LAST_NAME = "User"
PURCHASER_DISPLAY_NAME = f"{PURCHASER_FIRST_NAME} {PURCHASER_LAST_NAME}"


@pytest.fixture
def db_engine():
    """Create an isolated in-memory database for each test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(db_engine) -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session bound to the test engine."""
    session = sessionmaker(bind=db_engine, autocommit=False, autoflush=False)()
    yield session
    session.close()


@pytest.fixture
def app(db_session: Session) -> FastAPI:
    """FastAPI app with get_db overridden to the test session."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    application = FastAPI()
    application.include_router(api_router, prefix="/api/v1")
    application.dependency_overrides[get_db] = _override_get_db
    return application


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    """HTTP client for API tests."""
    return TestClient(app)


def make_access_token(
    department: Department = Department.purchasing,
    role: Role = Role.employee,
    user_id: UUID = TEST_USER_ID,
) -> str:
    """Build a JWT matching auth_service claims for RBAC tests."""
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(hours=1)
    payload = {
        "sub": str(user_id),
        "department": department.value,
        "role": role.value,
        "first_name": TEST_USER_FIRST_NAME,
        "last_name": TEST_USER_LAST_NAME,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


@pytest.fixture
def purchasing_headers() -> dict[str, str]:
    """Authorization header for a purchasing department user."""
    token = make_access_token(Department.purchasing, Role.employee)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def inventory_manager_headers() -> dict[str, str]:
    """Authorization header for an inventory manager."""
    token = make_access_token(Department.inventory, Role.manager)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def inventory_employee_headers() -> dict[str, str]:
    """Authorization header for an inventory employee (limited RBAC)."""
    token = make_access_token(Department.inventory, Role.employee)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers() -> dict[str, str]:
    """Authorization header for CEO / admin (any department)."""
    token = make_access_token(Department.sales, Role.admin)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def db(db_session: Session) -> Session:
    """Alias for db_session used by test_providers and test_exports."""
    return db_session


def make_raw_material(
    db: Session,
    label: str = "RM-DEFAULT",
    name: str = "Default Material",
) -> dict:
    """Insert a RawMaterial row and return its dict."""
    from api.barcode import generate_unique_barcode

    row = orm.RawMaterial(
        raw_material_label=label,
        raw_material_name=name,
        barcode=generate_unique_barcode(db, name),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"raw_material_id": row.raw_material_id}


def make_provider(
    db: Session,
    first: str = "Test",
    last: str = "Provider",
    **kwargs,
) -> dict:
    """Insert a Provider row and return its dict."""
    row = orm.Provider(first_name=first, last_name=last, **kwargs)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"provider_id": row.provider_id, "first_name": first, "last_name": last}


def make_purchaser(
    db: Session,
    first: str = PURCHASER_FIRST_NAME,
    last: str = PURCHASER_LAST_NAME,
) -> dict:
    """Insert a Purchaser row and return its dict."""
    row = orm.Purchaser(first_name=first, last_name=last)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"purchaser_id": row.purchaser_id, "first_name": first, "last_name": last}


def make_purchase(
    db: Session,
    raw_material_id: UUID,
    provider_id: UUID,
    quantity: float = 10.0,
    unit_price: float = 5.0,
    purchaser_id: UUID | None = None,
    created_by: str | None = TEST_USER_DISPLAY_NAME,
) -> dict:
    """Insert a Purchasing row and return its dict."""
    row = orm.Purchasing(
        raw_material_id=raw_material_id,
        provider_id=provider_id,
        quantity=quantity,
        unit_price=unit_price,
        purchaser_id=purchaser_id,
        created_by=created_by,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"operation_id": row.operation_id}


@pytest.fixture
def seed_catalog(db_session: Session) -> dict[str, UUID]:
    """Insert one raw material and one provider; return their ids."""
    from api.barcode import generate_unique_barcode

    material = orm.RawMaterial(
        raw_material_label="RM-TEST",
        raw_material_name="Test Material",
        barcode=generate_unique_barcode(db_session, "Test Material"),
    )
    provider = orm.Provider(first_name="Test", last_name="Supplier")
    purchaser = orm.Purchaser(first_name=PURCHASER_FIRST_NAME, last_name=PURCHASER_LAST_NAME)
    db_session.add_all([material, provider, purchaser])
    db_session.commit()
    db_session.refresh(material)
    db_session.refresh(provider)
    db_session.refresh(purchaser)
    return {
        "raw_material_id": material.raw_material_id,
        "provider_id": provider.provider_id,
        "purchaser_id": purchaser.purchaser_id,
    }
