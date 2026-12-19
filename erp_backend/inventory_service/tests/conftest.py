"""Shared fixtures: in-memory SQLite DB, test app, JWT helpers."""

import os
from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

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

TEST_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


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
    department: Department = Department.inventory,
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
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


@pytest.fixture
def inventory_headers() -> dict[str, str]:
    """Authorization header for an inventory department user."""
    token = make_access_token(Department.inventory, Role.employee)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def production_headers() -> dict[str, str]:
    """Authorization header for a production department user."""
    token = make_access_token(Department.production, Role.employee)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers() -> dict[str, str]:
    """Authorization header for an admin user."""
    token = make_access_token(Department.sales, Role.admin)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def purchasing_headers() -> dict[str, str]:
    """Authorization header for a purchasing employee (no list access)."""
    token = make_access_token(Department.purchasing, Role.employee)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def purchasing_manager_headers() -> dict[str, str]:
    """Authorization header for a purchasing manager (inventory list access)."""
    token = make_access_token(Department.purchasing, Role.manager)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def seed_inventory(db_session: Session) -> dict[str, UUID]:
    """Insert one inventory row and one history row; return their ids."""
    entry = datetime(2026, 3, 1, 10, 0, 0, tzinfo=timezone.utc)
    exit_op = datetime(2026, 3, 15, 14, 0, 0, tzinfo=timezone.utc)
    row = orm.Inventory(
        raw_material_id=uuid4(),
        quantity=100.0,
        entry_date=entry,
    )
    db_session.add(row)
    db_session.commit()
    db_session.refresh(row)

    history = orm.InventoryHistory(
        inventory_id=row.id,
        exit_quantity=10.0,
        current_quantity=90.0,
        previous_quantity=100.0,
        occurred_at=exit_op,
    )
    db_session.add(history)
    db_session.commit()
    db_session.refresh(history)

    return {
        "inventory_id": row.id,
        "log_inventory_id": history.log_inventory_id,
    }
