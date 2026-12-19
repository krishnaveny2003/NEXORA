from sqlalchemy import text
from sqlalchemy.orm import Session

NO_DATA_HINT = (
    "No analytics mart data. Start ERP + run PySpark ETL "
    "(Airflow DAG erp_analytics_full_etl or POST /api/v1/admin/etl/run)."
)


def latest_pipeline_run_id(db: Session) -> str | None:
    row = db.execute(
        text(
            """
            SELECT pipeline_run_id
            FROM etl.pipeline_runs
            WHERE status = 'success'
            ORDER BY finished_at DESC NULLS LAST
            LIMIT 1
            """
        )
    ).first()
    return row[0] if row else None


def analytics_data_available(db: Session) -> bool:
    row = db.execute(text("SELECT 1 FROM mart.purchasing_enriched LIMIT 1")).first()
    return row is not None
