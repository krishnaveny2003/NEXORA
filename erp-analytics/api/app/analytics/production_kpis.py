from sqlalchemy import text
from sqlalchemy.orm import Session

from api.app.db.queries import analytics_data_available, latest_pipeline_run_id


def production_summary(db: Session) -> dict:
    if not analytics_data_available(db):
        return {
            "pipeline_run_id": None,
            "intermediary_count": 0,
            "final_count": 0,
            "waste_cost": 0.0,
            "total_production_cost": 0.0,
        }
    row = db.execute(
        text(
            """
            SELECT
                (SELECT COUNT(*) FROM mart.production_intermediary_enriched) AS intermediary_count,
                (SELECT COUNT(*) FROM mart.production_final_enriched) AS final_count,
                COALESCE((SELECT SUM(price) FROM mart.production_waste), 0) AS waste_cost,
                COALESCE(
                    (SELECT SUM(total_cost) FROM mart.production_intermediary_enriched), 0
                ) + COALESCE(
                    (SELECT SUM(total_cost) FROM mart.production_final_enriched), 0
                ) AS total_production_cost
            """
        )
    ).mappings().one()
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "intermediary_count": int(row["intermediary_count"]),
        "final_count": int(row["final_count"]),
        "waste_cost": float(row["waste_cost"]),
        "total_production_cost": float(row["total_production_cost"]),
    }
