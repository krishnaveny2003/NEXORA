import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from db.base import Base


def _database_url() -> str:
    """Build PostgreSQL URL from environment variables."""
    return os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5435/production_db",
    )


engine = create_engine(_database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Yield a database session for FastAPI dependency injection."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables if they do not exist, then apply schema sync."""
    from models import orm  # noqa: F401
    from db.schema_sync import ensure_schema

    Base.metadata.create_all(bind=engine)
    ensure_schema()
