"""Shared Airflow DAG defaults and PySpark ETL callables."""

import logging
from datetime import datetime, timedelta

DEFAULT_ARGS = {
    "owner": "erp-analytics",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
}

DEFAULT_START_DATE = datetime(2025, 1, 1)
DOMAIN_ORDER = ["auth", "purchase", "inventory", "production", "sales"]

logger = logging.getLogger(__name__)


def check_erp_services_health() -> None:
    from sqlalchemy import create_engine, text

    from extractor_loader.config import get_settings

    settings = get_settings()
    urls = {
        "auth": settings.auth_database_url,
        "purchase": settings.purchase_database_url,
        "inventory": settings.inventory_database_url,
        "production": settings.production_database_url,
        "sales": settings.sales_database_url,
    }
    failed = []
    for name, url in urls.items():
        try:
            engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 5})
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Health OK: %s", name)
        except Exception as exc:
            logger.error("Health FAIL: %s — %s", name, exc)
            failed.append(name)
    if failed:
        raise RuntimeError(f"ERP services unreachable: {failed}")


def run_domain_etl(domain: str, incremental: bool = True) -> str:
    """Extract a single domain only — no cross-domain mart build."""
    from extractor_loader.run_pipeline import run_pipeline

    return run_pipeline(domains=[domain], build_marts=False, incremental=incremental)


def run_mart_build(incremental: bool = True) -> str:
    """Full re-extract + build all mart.* tables (cross-domain joins included)."""
    from extractor_loader.run_pipeline import run_pipeline

    return run_pipeline(domains=DOMAIN_ORDER, build_marts=True, incremental=incremental)


def run_full_etl(domains: list[str] | None = None, incremental: bool = True) -> str:
    """Full pipeline: extract all domains + build marts."""
    from extractor_loader.run_pipeline import run_pipeline

    return run_pipeline(domains=domains, incremental=incremental)
