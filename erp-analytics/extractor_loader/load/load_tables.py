"""Load PySpark DataFrames into analytics mart tables + ETL run metadata."""

import json
import logging
from datetime import datetime, timezone

from pyspark.sql import DataFrame
from sqlalchemy import text

from extractor_loader.db.analytics_connection import get_analytics_engine, jdbc_analytics

logger = logging.getLogger(__name__)


def load_table(df: DataFrame, schema: str, table: str, mode: str = "append") -> int:
    if df.isEmpty():
        logger.warning("Skipping empty load for %s.%s", schema, table)
        return 0
    url, props = jdbc_analytics()
    count = df.count()
    qualified = f'"{schema}"."{table}"'
    (
        df.write.format("jdbc")
        .option("url", url)
        .option("dbtable", qualified)
        .option("user", props["user"])
        .option("password", props["password"])
        .option("driver", props["driver"])
        .mode(mode)
        .save()
    )
    logger.info("Loaded %s rows into %s.%s", count, schema, table)
    return count


EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def get_domain_watermark(domain: str) -> datetime:
    engine = get_analytics_engine()
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT last_extract_at FROM etl.domain_watermarks WHERE domain = :domain"),
            {"domain": domain},
        ).fetchone()
    if row is None:
        return EPOCH
    ts = row[0]
    return ts.replace(tzinfo=timezone.utc) if ts.tzinfo is None else ts


def update_domain_watermark(domain: str, run_id: str, watermark: datetime) -> None:
    engine = get_analytics_engine()
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO etl.domain_watermarks (domain, last_extract_at, last_run_id, updated_at)
                VALUES (:domain, :ts, :run_id, NOW())
                ON CONFLICT (domain) DO UPDATE
                    SET last_extract_at = EXCLUDED.last_extract_at,
                        last_run_id     = EXCLUDED.last_run_id,
                        updated_at      = NOW()
                """
            ),
            {"domain": domain, "ts": watermark.isoformat(), "run_id": run_id},
        )


def record_pipeline_start(run_id: str) -> None:
    engine = get_analytics_engine()
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO etl.pipeline_runs (pipeline_run_id, status)
                VALUES (:run_id, 'running')
                ON CONFLICT (pipeline_run_id) DO UPDATE SET status = 'running', started_at = NOW()
                """
            ),
            {"run_id": run_id},
        )


def record_pipeline_finish(run_id: str, row_counts: dict[str, int], status: str = "success") -> None:
    engine = get_analytics_engine()
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                UPDATE etl.pipeline_runs
                SET status = :status, finished_at = NOW(), row_counts = CAST(:counts AS jsonb)
                WHERE pipeline_run_id = :run_id
                """
            ),
            {"run_id": run_id, "status": status, "counts": json.dumps(row_counts)},
        )
