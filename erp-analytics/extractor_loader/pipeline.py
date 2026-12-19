"""Domain ETL steps: PySpark extract → transform (in-memory; no warehouse load)."""

import logging
from datetime import datetime
from typing import Callable

from pyspark.sql import DataFrame, SparkSession

from extractor_loader.db.source_connections import SourceConnections
from extractor_loader.extract import auth, inventory, production, purchase, sales
from extractor_loader.transform.build_marts import DomainFrames
from extractor_loader.transform.clean_tables import clean_domain

logger = logging.getLogger(__name__)

EXTRACTORS: dict[str, Callable] = {
    "auth": auth.extract_auth,
    "purchase": purchase.extract_purchase,
    "inventory": inventory.extract_inventory,
    "production": production.extract_production,
    "sales": sales.extract_sales,
}

DOMAIN_SCHEMA = {
    "auth": "auth",
    "purchase": "purchase",
    "inventory": "inventory",
    "production": "production",
    "sales": "sales",
}


def extract_domain(
    spark: SparkSession,
    domain: str,
    connections: SourceConnections | None = None,
    since: datetime | None = None,
) -> tuple[str, dict[str, DataFrame]]:
    if domain not in EXTRACTORS:
        raise ValueError(f"Unknown domain: {domain}")
    schema = DOMAIN_SCHEMA[domain]
    logger.info("Extract domain=%s schema=%s since=%s", domain, schema, since)
    raw = EXTRACTORS[domain](spark, connections, since=since)
    return schema, clean_domain(raw, schema)


def extract_all_domains(
    spark: SparkSession,
    domains: list[str],
    connections: SourceConnections | None = None,
    watermarks: dict[str, datetime] | None = None,
) -> DomainFrames:
    frames: DomainFrames = {}
    for domain in domains:
        since = (watermarks or {}).get(domain)
        schema, tables = extract_domain(spark, domain, connections, since=since)
        frames[schema] = tables
    return frames
