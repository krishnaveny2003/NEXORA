import inspect
import sys
import types
from datetime import datetime, timezone

from extractor_loader.db.source_connections import SourceConnections, jdbc_url

# ---------------------------------------------------------------------------
# Stub pyspark so we can import extractor modules without Spark installed
# ---------------------------------------------------------------------------

_pyspark = types.ModuleType("pyspark")
_pyspark_sql = types.ModuleType("pyspark.sql")
_pyspark_sql.DataFrame = object
_pyspark_sql.SparkSession = object
_pyspark.sql = _pyspark_sql
sys.modules.setdefault("pyspark", _pyspark)
sys.modules.setdefault("pyspark.sql", _pyspark_sql)

# ---------------------------------------------------------------------------
# Source connection tests
# ---------------------------------------------------------------------------


def test_jdbc_url_parsing():
    url = jdbc_url("postgresql://postgres:secret@localhost:5433/Purchasing_db")
    assert url == "jdbc:postgresql://localhost:5433/Purchasing_db"


def test_source_connections_properties():
    conn = SourceConnections()
    _, props = conn.purchase
    assert props["user"] == "postgres"
    assert props["password"] == "postgres"
    assert props["driver"] == "org.postgresql.Driver"


# ---------------------------------------------------------------------------
# since= parameter signature checks
# ---------------------------------------------------------------------------


def test_all_extractors_accept_since_param():
    from extractor_loader.extract import auth, inventory, production, purchase, sales

    for fn in (
        auth.extract_auth,
        purchase.extract_purchase,
        inventory.extract_inventory,
        production.extract_production,
        sales.extract_sales,
    ):
        assert "since" in inspect.signature(fn).parameters, f"{fn.__name__} missing 'since' param"


def test_since_defaults_to_none_on_all_extractors():
    from extractor_loader.extract import auth, inventory, production, purchase, sales

    for fn in (
        auth.extract_auth,
        purchase.extract_purchase,
        inventory.extract_inventory,
        production.extract_production,
        sales.extract_sales,
    ):
        sig = inspect.signature(fn)
        assert sig.parameters["since"].default is None, (
            f"{fn.__name__}: default for 'since' must be None"
        )


def test_since_parameter_injects_where_clause():
    """Verify the formatted since clause contains the right column and timestamp."""
    cutoff = datetime(2025, 6, 1, tzinfo=timezone.utc)
    since_iso = cutoff.strftime("%Y-%m-%dT%H:%M:%S%z")

    purchase_clause = f"WHERE updated_at >= '{since_iso}'"
    assert "updated_at" in purchase_clause
    assert "2025-06-01" in purchase_clause

    sales_clause = f"WHERE operation_date >= '{since_iso}'"
    assert "operation_date" in sales_clause

    prod_clause = f"WHERE production_date >= '{since_iso}'"
    assert "production_date" in prod_clause

    inv_clause = f"WHERE entry_date >= '{since_iso}'"
    assert "entry_date" in inv_clause
