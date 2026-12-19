import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from db.base import Base

_engine = None
_SessionLocal = None


def _get_engine():
    global _engine, _SessionLocal
    if _engine is None:
        url = os.getenv(
            "DATABASE_URL",
            "postgresql://postgres:postgres@localhost:5432/Purchasing_db",
        )
        _engine = create_engine(url, pool_pre_ping=True)
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
    return _engine


class _LazyEngine:
    """Proxy so module-level 'engine' stays importable while engine creation stays lazy."""
    def __getattr__(self, name):
        return getattr(_get_engine(), name)

    def connect(self, *a, **kw):
        return _get_engine().connect(*a, **kw)

    def execute(self, *a, **kw):
        return _get_engine().execute(*a, **kw)

    def begin(self, *a, **kw):
        return _get_engine().begin(*a, **kw)

    def dispose(self, *a, **kw):
        return _get_engine().dispose(*a, **kw)


class _LazySessionLocal:
    """Proxy so module-level 'SessionLocal' stays importable."""
    def __call__(self, *a, **kw):
        if _SessionLocal is None:
            _get_engine()
        return _SessionLocal(*a, **kw)

    def __getattr__(self, name):
        if _SessionLocal is None:
            _get_engine()
        return getattr(_SessionLocal, name)


engine = _LazyEngine()
SessionLocal = _LazySessionLocal()


def get_db():
    """Yield a database session for FastAPI dependency injection."""
    if _SessionLocal is None:
        _get_engine()
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables if they do not exist and apply schema migrations."""
    from db.schema_sync import ensure_schema
    from models import orm  # noqa: F401

    Base.metadata.create_all(bind=_get_engine())
    ensure_schema()
