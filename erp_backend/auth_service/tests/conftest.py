"""Shared fixtures for auth service tests."""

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
from core.security import hash_password  # noqa: E402
from db.base import Base  # noqa: E402
from db.session import get_db  # noqa: E402
from models import orm  # noqa: E402
from models.orm import Department, Role  # noqa: E402

get_settings.cache_clear()

TEST_ADMIN_ID = UUID("00000000-0000-0000-0000-000000000001")
TEST_USER_ID = UUID("00000000-0000-0000-0000-000000000002")


@pytest.fixture
def db_engine():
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
    session = sessionmaker(bind=db_engine, autocommit=False, autoflush=False)()
    yield session
    session.close()


@pytest.fixture
def app(db_session: Session) -> FastAPI:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    application = FastAPI()
    application.include_router(api_router, prefix="/api/v1")
    application.dependency_overrides[get_db] = _override_get_db
    return application


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


def _make_token(user_id: UUID, role: Role, department: Department) -> str:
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
def admin_headers() -> dict[str, str]:
    token = _make_token(TEST_ADMIN_ID, Role.admin, Department.inventory)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def employee_headers() -> dict[str, str]:
    token = _make_token(TEST_USER_ID, Role.employee, Department.sales)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def seed_admin(db_session: Session) -> orm.User:
    """Insert the admin user that owns the admin_headers token."""
    user = orm.User(
        user_id=TEST_ADMIN_ID,
        first_name="Admin",
        last_name="Test",
        email="admin@test.com",
        username="admin_test",
        password_hash=hash_password("AdminPass1"),
        department=Department.inventory,
        role=Role.admin,
    )
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def seed_user(db_session: Session) -> orm.User:
    """Insert a regular employee user."""
    user = orm.User(
        user_id=TEST_USER_ID,
        first_name="John",
        last_name="Doe",
        email="john@test.com",
        username="john_doe",
        password_hash=hash_password("UserPass1"),
        department=Department.sales,
        role=Role.employee,
    )
    db_session.add(user)
    db_session.commit()
    return user
