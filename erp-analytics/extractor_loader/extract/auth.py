from datetime import datetime

from pyspark.sql import DataFrame, SparkSession

from extractor_loader.db.source_connections import SourceConnections
from extractor_loader.extract._base import read_query

USERS_SQL = """
SELECT
    user_id,
    first_name,
    last_name,
    email,
    username,
    department::text AS department,
    role::text AS role
FROM users
"""


def extract_auth(
    spark: SparkSession,
    connections: SourceConnections | None = None,
    since: datetime | None = None,  # noqa: ARG001 — no updated_at on users; always full load
) -> dict[str, DataFrame]:
    connections = connections or SourceConnections()
    return {"users": read_query(spark, connections, "auth", USERS_SQL)}
