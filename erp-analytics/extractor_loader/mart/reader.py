"""Read extracted domain tables in Spark (in-memory during ETL)."""

from pyspark.sql import DataFrame

from extractor_loader.transform.build_marts import DomainFrames, _table


def read_domain_table(frames: DomainFrames, schema: str, table: str) -> DataFrame:
    return _table(frames, schema, table)
