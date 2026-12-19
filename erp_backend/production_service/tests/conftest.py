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

os.environ["JWT_SECRET"] = "test-jwt-secret"
os.environ["JWT_ALGORITHM"] = "HS256"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["INTERNAL_SERVICE_KEY"] = "test-internal-key"

from api.router import api_router  # noqa: E402
from config import get_settings  # noqa: E402
from db.base import Base  # noqa: E402
from db.session import get_db  # noqa: E402
from models import orm  # noqa: E402, F401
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
    department: Department = Department.production,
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
def production_headers() -> dict[str, str]:
    """Authorization header for a production department user."""
    token = make_access_token(Department.production, Role.employee)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sales_headers() -> dict[str, str]:
    """Authorization header for a sales department user."""
    token = make_access_token(Department.sales, Role.employee)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers() -> dict[str, str]:
    """Authorization header for an admin user."""
    token = make_access_token(Department.purchasing, Role.admin)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def internal_headers() -> dict[str, str]:
    """Service-to-service auth header for internal endpoints."""
    return {"X-Service-Key": "test-internal-key"}
