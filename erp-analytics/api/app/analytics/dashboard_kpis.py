from sqlalchemy import text
from sqlalchemy.orm import Session

from api.app.analytics import (
    auth_kpis,
    inventory_kpis,
    production_kpis,
    purchase_kpis,
    sales_kpis,
)
from api.app.db.queries import analytics_data_available, latest_pipeline_run_id


def dashboard_overview(db: Session) -> dict:
    run_id = latest_pipeline_run_id(db)
    by_domain = []
    if analytics_data_available(db):
        rows = db.execute(
            text(
                """
                SELECT 'auth' AS source_domain, COUNT(*) AS fact_count FROM mart.auth_users
                UNION ALL SELECT 'purchase', COUNT(*) FROM mart.purchasing_enriched
                UNION ALL SELECT 'inventory', COUNT(*) FROM mart.inventory_enriched
                UNION ALL SELECT 'production', COUNT(*) FROM mart.production_final_enriched
                UNION ALL SELECT 'sales', COUNT(*) FROM mart.sales_enriched
                """
            )
        ).mappings().all()
        by_domain = [dict(r) for r in rows]

    return {
        "pipeline_run_id": run_id,
        "facts_by_domain": by_domain,
        "sales": sales_kpis.sales_summary(db),
        "purchase": purchase_kpis.purchase_summary(db),
        "inventory": inventory_kpis.inventory_summary(db),
        "production": production_kpis.production_summary(db),
    }
