"""Load mart.* merged tables into analytics database."""

import logging

from pyspark.sql import DataFrame
from sqlalchemy import text

from extractor_loader.db.analytics_connection import get_analytics_engine, jdbc_analytics
from extractor_loader.load.load_tables import load_table

logger = logging.getLogger(__name__)

MART_TABLES = [
    "auth_users",
    "purchasing_enriched",
    "inventory_enriched",
    "inventory_notifications_enriched",
    "sales_enriched",
    "production_intermediary_enriched",
    "production_final_enriched",
    "production_waste",
    "supply_chain",
]

MART_PKS: dict[str, list[str]] = {
    "auth_users": ["user_id"],
    "purchasing_enriched": ["operation_id"],
    "inventory_enriched": ["inventory_id"],
    "inventory_notifications_enriched": ["notification_id"],
    "sales_enriched": ["operation_id"],
    "production_intermediary_enriched": ["intermediary_product_id"],
    "production_final_enriched": ["final_product_id"],
    "production_waste": ["waste_id"],
    "supply_chain": ["purchase_operation_id", "inventory_id", "intermediary_product_id", "final_product_id"],
}

_STAGING = "mart_staging"


def truncate_marts() -> None:
    qualified = ", ".join(f'"mart"."{t}"' for t in MART_TABLES)
    engine = get_analytics_engine()
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {qualified} CASCADE"))


def _upsert_from_staging(conn, table: str, pks: list[str]) -> None:
    cols_row = conn.execute(
        text(
            """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'mart' AND table_name = :tbl
            ORDER BY ordinal_position
            """
        ),
        {"tbl": table},
    ).fetchall()
    cols = [r[0] for r in cols_row]

    non_pk = [c for c in cols if c not in pks]
    col_list = ", ".join(f'"{c}"' for c in cols)
    staging_col_list = ", ".join(f's."{c}"' for c in cols)
    # ON CONFLICT DO UPDATE references new row via EXCLUDED, not the staging alias
    update_set = ", ".join(f'"{c}" = EXCLUDED."{c}"' for c in non_pk)

    if update_set:
        sql = f"""
            INSERT INTO mart."{table}" ({col_list})
            SELECT {staging_col_list} FROM {_STAGING}."{table}" s
            ON CONFLICT ({', '.join(f'"{p}"' for p in pks)})
            DO UPDATE SET {update_set}
        """
    else:
        sql = f"""
            INSERT INTO mart."{table}" ({col_list})
            SELECT {staging_col_list} FROM {_STAGING}."{table}" s
            ON CONFLICT DO NOTHING
        """
    conn.execute(text(sql))


def _ensure_staging_schema(conn) -> None:
    conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {_STAGING}"))


def _load_to_staging(df: DataFrame, table: str) -> None:
    url, props = jdbc_analytics()
    qualified = f'"{_STAGING}"."{table}"'
    (
        df.write.format("jdbc")
        .option("url", url)
        .option("dbtable", qualified)
        .option("user", props["user"])
        .option("password", props["password"])
        .option("driver", props["driver"])
        .mode("overwrite")
        .save()
    )


def load_marts(tables: dict[str, DataFrame], incremental: bool = False) -> dict[str, int]:
    if not incremental:
        truncate_marts()
        counts: dict[str, int] = {}
        for name in MART_TABLES:
            if name not in tables:
                continue
            counts[f"mart.{name}"] = load_table(tables[name], "mart", name)
        return counts

    # Incremental: write new rows to staging, then upsert into mart
    engine = get_analytics_engine()
    # Ensure staging schema exists before any Spark JDBC write attempts it
    with engine.begin() as conn:
        _ensure_staging_schema(conn)
    counts = {}
    for name in MART_TABLES:
        if name not in tables:
            continue
        df = tables[name]
        if df.isEmpty():
            logger.info("Skipping empty incremental load for mart.%s", name)
            continue
        row_count = df.count()
        _load_to_staging(df, name)
        pks = MART_PKS.get(name, [])
        with engine.begin() as conn:
            _upsert_from_staging(conn, name, pks)
            conn.execute(text(f'DROP TABLE IF EXISTS {_STAGING}."{name}"'))
        counts[f"mart.{name}"] = row_count
        logger.info("Upserted %s rows into mart.%s", row_count, name)
    return counts
