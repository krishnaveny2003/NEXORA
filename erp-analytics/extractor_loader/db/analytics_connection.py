from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from extractor_loader.config import get_settings

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "analytics_db" / "schema"
MARTS_SQL = SCHEMA_DIR / "analytics_marts.sql"


def get_analytics_engine() -> Engine:
    return create_engine(get_settings().analytics_database_url, pool_pre_ping=True)


def jdbc_analytics() -> tuple[str, dict[str, str]]:
    from extractor_loader.db.source_connections import jdbc_properties, jdbc_url

    url = get_settings().analytics_database_url
    return jdbc_url(url), jdbc_properties(url)


def init_analytics_schema(engine: Engine | None = None) -> None:
    engine = engine or get_analytics_engine()
    with engine.begin() as conn:
        conn.execute(text(MARTS_SQL.read_text(encoding="utf-8")))
