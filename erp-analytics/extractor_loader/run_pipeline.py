"""Manual / Airflow ETL entrypoint: extract services → build mart.* → load analytics DB."""

import argparse
import logging
from datetime import datetime, timezone
from uuid import uuid4

from extractor_loader.db.analytics_connection import init_analytics_schema
from extractor_loader.load.load_tables import (
    get_domain_watermark,
    record_pipeline_finish,
    record_pipeline_start,
    update_domain_watermark,
)
from extractor_loader.load.load_marts import load_marts
from extractor_loader.pipeline import extract_all_domains
from extractor_loader.spark_session import get_spark
from extractor_loader.transform.build_marts import build_all_marts

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

DOMAIN_ORDER = ["auth", "purchase", "inventory", "production", "sales"]


def run_pipeline(
    pipeline_run_id: str | None = None,
    domains: list[str] | None = None,
    build_marts: bool = True,
    incremental: bool = False,
) -> str:
    run_id = pipeline_run_id or str(uuid4())
    target_domains = domains or DOMAIN_ORDER
    logger.info(
        "Starting pipeline run %s domains=%s build_marts=%s incremental=%s",
        run_id, target_domains, build_marts, incremental,
    )
    init_analytics_schema()
    record_pipeline_start(run_id)

    # Capture run start time before any extraction so watermarks are conservative
    run_start = datetime.now(timezone.utc)

    watermarks: dict[str, datetime] = {}
    if incremental:
        for domain in target_domains:
            watermarks[domain] = get_domain_watermark(domain)
            logger.info("Watermark %s => %s", domain, watermarks[domain])

    all_counts: dict[str, int] = {}
    spark = get_spark()
    try:
        frames = extract_all_domains(spark, target_domains, watermarks=watermarks if incremental else None)
        if build_marts:
            mart_dfs = build_all_marts(frames)
            all_counts.update(load_marts(mart_dfs, incremental=incremental))

        if incremental and build_marts:
            for domain in target_domains:
                update_domain_watermark(domain, run_id, run_start)
                logger.info("Advanced watermark %s => %s", domain, run_start)

        record_pipeline_finish(run_id, all_counts, status="success")
        logger.info("Pipeline %s finished: %s", run_id, all_counts)
        return run_id
    except Exception:
        record_pipeline_finish(run_id, all_counts, status="failed")
        raise
    finally:
        spark.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ERP analytics ETL pipeline (PySpark)")
    parser.add_argument("--run-id", dest="run_id", default=None)
    parser.add_argument(
        "--domain",
        action="append",
        dest="domains",
        choices=DOMAIN_ORDER,
        help="Extract only selected domain(s); repeatable (all domains needed for full marts)",
    )
    parser.add_argument(
        "--skip-marts",
        action="store_true",
        help="Skip merged mart tables (cross-schema joins)",
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Delta load: use per-domain watermarks and upsert instead of truncate+insert",
    )
    args = parser.parse_args()
    run_pipeline(
        pipeline_run_id=args.run_id,
        domains=args.domains,
        build_marts=not args.skip_marts,
        incremental=args.incremental,
    )


if __name__ == "__main__":
    main()
