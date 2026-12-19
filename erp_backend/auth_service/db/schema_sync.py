from sqlalchemy import text

from db.session import engine
from logger import get_logger

logger = get_logger(__name__)

_MIGRATIONS = [
    (
        "users.is_active",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE",
    ),
]


def _run_ddl(name: str, ddl: str) -> None:
    try:
        with engine.begin() as conn:
            conn.execute(text(ddl))
        logger.debug("Schema step ok: %s", name)
    except Exception as exc:
        logger.warning("Schema step %s failed: %s", name, exc)


_HARDENING_MIGRATIONS = [
    ("users.created_at", """ALTER TABLE users ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("users.updated_at", """ALTER TABLE users ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
]


def ensure_schema() -> None:
    """Apply idempotent schema fixes on startup."""
    for name, ddl in _MIGRATIONS:
        _run_ddl(name, ddl)
    for name, ddl in _HARDENING_MIGRATIONS:
        _run_ddl(name, ddl)
    logger.info("auth_service schema sync complete")
