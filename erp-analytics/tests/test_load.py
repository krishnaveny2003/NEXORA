import inspect
import sys
import types
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

# ---------------------------------------------------------------------------
# PySpark stub — must be set before any extractor_loader import
# ---------------------------------------------------------------------------

def _ensure_pyspark_stub() -> None:
    pyspark_stub = types.ModuleType("pyspark")
    pyspark_sql_stub = types.ModuleType("pyspark.sql")
    pyspark_sql_stub.DataFrame = object
    pyspark_stub.sql = pyspark_sql_stub
    sys.modules.setdefault("pyspark", pyspark_stub)
    sys.modules.setdefault("pyspark.sql", pyspark_sql_stub)


_ensure_pyspark_stub()

# ---------------------------------------------------------------------------
# Schema-level tests (no PySpark needed)
# ---------------------------------------------------------------------------


def test_marts_schema_exists():
    schema = Path(__file__).resolve().parents[1] / "analytics_db" / "schema" / "analytics_marts.sql"
    content = schema.read_text(encoding="utf-8")
    assert "CREATE SCHEMA IF NOT EXISTS mart" in content
    assert "CREATE TABLE IF NOT EXISTS mart.purchasing_enriched" in content
    assert "CREATE TABLE IF NOT EXISTS mart.sales_enriched" in content
    assert "CREATE TABLE IF NOT EXISTS mart.auth_users" in content
    assert "CREATE TABLE IF NOT EXISTS etl.pipeline_runs" in content


def test_domain_watermarks_schema_exists():
    schema = Path(__file__).resolve().parents[1] / "analytics_db" / "schema" / "analytics_marts.sql"
    content = schema.read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS etl.domain_watermarks" in content
    assert "last_extract_at" in content
    for domain in ("auth", "purchase", "inventory", "production", "sales"):
        assert f"'{domain}'" in content


def test_reorder_alerts_view_in_schema():
    schema = Path(__file__).resolve().parents[1] / "analytics_db" / "schema" / "analytics_marts.sql"
    content = schema.read_text(encoding="utf-8")
    assert "CREATE OR REPLACE VIEW mart.reorder_alerts" in content
    assert "days_until_stockout" in content
    assert "alert_level" in content
    assert "daily_consumption_rate" in content
    assert "CREATE SCHEMA IF NOT EXISTS streaming" not in content


# ---------------------------------------------------------------------------
# EPOCH constant
# ---------------------------------------------------------------------------


def test_watermark_epoch_constant():
    from extractor_loader.load.load_tables import EPOCH
    assert EPOCH == datetime(1970, 1, 1, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# MART_PKS — every table must have a PK definition
# ---------------------------------------------------------------------------


def test_mart_pks_covers_all_tables():
    from extractor_loader.load.load_marts import MART_PKS, MART_TABLES

    for table in MART_TABLES:
        assert table in MART_PKS, f"MART_PKS missing entry for '{table}'"
        assert len(MART_PKS[table]) >= 1, f"MART_PKS['{table}'] must have at least one PK column"


def test_mart_pks_supply_chain_composite():
    from extractor_loader.load.load_marts import MART_PKS
    assert len(MART_PKS["supply_chain"]) == 4


# ---------------------------------------------------------------------------
# load_marts() signature / mode behaviour
# ---------------------------------------------------------------------------


def test_load_marts_incremental_flag_accepted():
    from extractor_loader.load.load_marts import load_marts
    sig = inspect.signature(load_marts)
    assert "incremental" in sig.parameters
    assert sig.parameters["incremental"].default is False


def test_load_marts_full_mode_calls_truncate():
    """Full mode (incremental=False) must call truncate_marts before loading."""
    from extractor_loader.load.load_marts import load_marts

    mock_df = MagicMock()
    mock_df.isEmpty.return_value = True  # empty DF → load_table skipped

    with patch("extractor_loader.load.load_marts.truncate_marts") as mock_truncate, \
         patch("extractor_loader.load.load_marts.load_table"):
        load_marts({"purchasing_enriched": mock_df}, incremental=False)
        mock_truncate.assert_called_once()


def test_load_marts_incremental_mode_skips_truncate():
    """Incremental mode must NOT call truncate_marts."""
    from extractor_loader.load.load_marts import load_marts

    mock_df = MagicMock()
    mock_df.isEmpty.return_value = True  # empty DF → upsert path skipped

    with patch("extractor_loader.load.load_marts.truncate_marts") as mock_truncate, \
         patch("extractor_loader.load.load_marts.load_table"):
        load_marts({"purchasing_enriched": mock_df}, incremental=True)
        mock_truncate.assert_not_called()


def test_load_marts_incremental_nonempty_calls_upsert():
    """Incremental mode with a non-empty DF must call _load_to_staging and _upsert_from_staging."""
    from extractor_loader.load.load_marts import load_marts

    mock_df = MagicMock()
    mock_df.isEmpty.return_value = False
    mock_df.count.return_value = 5

    mock_engine = MagicMock()
    mock_conn = MagicMock()
    mock_engine.begin.return_value.__enter__ = lambda s: mock_conn
    mock_engine.begin.return_value.__exit__ = MagicMock(return_value=False)

    with patch("extractor_loader.load.load_marts.truncate_marts"), \
         patch("extractor_loader.load.load_marts._load_to_staging") as mock_stage, \
         patch("extractor_loader.load.load_marts._upsert_from_staging") as mock_upsert, \
         patch("extractor_loader.load.load_marts.get_analytics_engine", return_value=mock_engine):
        counts = load_marts({"purchasing_enriched": mock_df}, incremental=True)

        mock_stage.assert_called_once_with(mock_df, "purchasing_enriched")
        mock_upsert.assert_called_once()
        assert counts.get("mart.purchasing_enriched") == 5


def test_load_marts_full_mode_empty_df_returns_zero_count():
    """load_table handles empty DFs internally (logs warning, returns 0); counts reflect that."""
    from extractor_loader.load.load_marts import load_marts

    mock_df = MagicMock()
    mock_df.isEmpty.return_value = True

    with patch("extractor_loader.load.load_marts.truncate_marts"), \
         patch("extractor_loader.load.load_marts.load_table", return_value=0) as mock_load:
        counts = load_marts({"purchasing_enriched": mock_df}, incremental=False)
        mock_load.assert_called_once()
        assert counts.get("mart.purchasing_enriched") == 0


# ---------------------------------------------------------------------------
# run_pipeline incremental signature
# ---------------------------------------------------------------------------


def test_run_pipeline_incremental_param_exists():
    from extractor_loader.run_pipeline import run_pipeline
    sig = inspect.signature(run_pipeline)
    assert "incremental" in sig.parameters
    assert sig.parameters["incremental"].default is False
