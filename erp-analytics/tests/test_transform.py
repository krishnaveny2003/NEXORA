import inspect
import sys
import types

import pytest

# ---------------------------------------------------------------------------
# PySpark stub for import-only checks
# ---------------------------------------------------------------------------

def _ensure_pyspark_stub() -> None:
    pyspark_stub = types.ModuleType("pyspark")
    pyspark_sql_stub = types.ModuleType("pyspark.sql")
    pyspark_functions_stub = types.ModuleType("pyspark.sql.functions")
    pyspark_types_stub = types.ModuleType("pyspark.sql.types")
    pyspark_sql_stub.DataFrame = object
    pyspark_sql_stub.SparkSession = object
    pyspark_stub.sql = pyspark_sql_stub
    sys.modules.setdefault("pyspark", pyspark_stub)
    sys.modules.setdefault("pyspark.sql", pyspark_sql_stub)
    sys.modules.setdefault("pyspark.sql.functions", pyspark_functions_stub)
    sys.modules.setdefault("pyspark.sql.types", pyspark_types_stub)


_ensure_pyspark_stub()

# ---------------------------------------------------------------------------
# Structural / interface tests (no live Spark session needed)
# ---------------------------------------------------------------------------


def test_build_all_marts_returns_expected_keys():
    """build_all_marts must expose all mart table names as dict keys."""
    from extractor_loader.transform.build_marts import build_all_marts
    from extractor_loader.load.load_marts import MART_TABLES

    sig = inspect.signature(build_all_marts)
    assert "frames" in sig.parameters

    # Verify the function references all expected mart table names in its source
    import inspect as insp
    src = insp.getsource(build_all_marts)
    for table in ("auth_users", "purchasing_enriched", "sales_enriched",
                  "supply_chain", "production_waste"):
        assert table in src, f"build_all_marts missing reference to '{table}'"


def test_build_supply_chain_uses_dropduplicates_on_pk():
    """supply_chain dedup must be on the 4-column composite PK."""
    from extractor_loader.transform import build_marts
    import inspect as insp
    src = insp.getsource(build_marts.build_supply_chain)
    assert "dropDuplicates" in src
    assert "purchase_operation_id" in src
    assert "inventory_id" in src
    assert "intermediary_product_id" in src
    assert "final_product_id" in src


def test_supply_chain_covers_four_join_paths():
    """build_supply_chain must handle: via_inter, via_final, inventory_only, purchase_only."""
    from extractor_loader.transform import build_marts
    import inspect as insp
    src = insp.getsource(build_marts.build_supply_chain)
    for branch in ("via_inter", "via_final", "inventory_only", "purchase_only"):
        assert branch in src, f"Missing join branch '{branch}' in build_supply_chain"


def test_build_marts_mart_names_match_load_tables():
    """Keys returned by build_all_marts must match MART_TABLES in load_marts."""
    from extractor_loader.transform.build_marts import build_all_marts
    from extractor_loader.load.load_marts import MART_TABLES
    import inspect as insp

    src = insp.getsource(build_all_marts)
    for table in MART_TABLES:
        assert table in src, f"build_all_marts doesn't reference mart table '{table}'"


def test_clean_domain_signature():
    """clean_domain takes a dict of tables and a schema name."""
    from extractor_loader.transform.clean_tables import clean_domain

    sig = inspect.signature(clean_domain)
    assert "tables" in sig.parameters
    assert "schema" in sig.parameters


def test_reorder_alerts_view_sql_is_valid_postgresql():
    """The reorder_alerts view SQL must contain all required CTE names."""
    schema = __import__("pathlib").Path(__file__).resolve().parents[1] / \
             "analytics_db" / "schema" / "analytics_marts.sql"
    content = schema.read_text(encoding="utf-8")
    view_start = content.find("CREATE OR REPLACE VIEW mart.reorder_alerts")
    assert view_start != -1
    view_sql = content[view_start:]
    for cte in ("consumption", "current_stock", "rates"):
        assert cte in view_sql, f"Missing CTE '{cte}' in reorder_alerts view"
    assert "daily_consumption_rate" in view_sql
    assert "days_until_stockout" in view_sql
    assert "'critical'" in view_sql
    assert "'warning'" in view_sql
    assert "'ok'" in view_sql


# ---------------------------------------------------------------------------
# Spark integration test (requires pyspark + Java — runs in Docker only)
# ---------------------------------------------------------------------------

pyspark_available = False
try:
    import importlib
    importlib.import_module("pyspark")
    from pyspark.sql import SparkSession as _SparkSession
    _SparkSession.builder.master("local[1]").appName("probe").getOrCreate().stop()
    pyspark_available = True
except Exception:
    pass


@pytest.mark.skipif(not pyspark_available, reason="PySpark not available locally")
def test_clean_table_casts_user_id_to_string():
    from pyspark.sql import SparkSession
    from pyspark.sql import types as T
    from extractor_loader.transform.clean_tables import clean_table

    spark = SparkSession.builder.master("local[1]").appName("test-transform").getOrCreate()
    try:
        users = spark.createDataFrame(
            [("11111111-1111-1111-1111-111111111111", "Ada", "Lovelace")],
            schema=T.StructType(
                [
                    T.StructField("user_id", T.StringType()),
                    T.StructField("first_name", T.StringType()),
                    T.StructField("last_name", T.StringType()),
                ]
            ),
        )
        cleaned = clean_table("auth.users", users)
        assert cleaned.schema["user_id"].dataType == T.StringType()
    finally:
        spark.stop()
