from pyspark.sql import DataFrame, SparkSession

from extractor_loader.db.source_connections import SourceConnections


def read_query(
    spark: SparkSession,
    connections: SourceConnections,
    source: str,
    query: str,
) -> DataFrame:
    url, props = getattr(connections, source)
    wrapped = f"({query}) AS src"
    return spark.read.jdbc(url=url, table=wrapped, properties=props)
