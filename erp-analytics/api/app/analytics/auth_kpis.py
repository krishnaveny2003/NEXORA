from sqlalchemy import text
from sqlalchemy.orm import Session

from api.app.db.queries import analytics_data_available, latest_pipeline_run_id


def auth_summary(db: Session) -> dict:
    if not analytics_data_available(db):
        return {"pipeline_run_id": None, "user_count": 0, "by_department": []}
    user_count = db.execute(text("SELECT COUNT(*) FROM mart.auth_users")).scalar()
    rows = db.execute(
        text(
            """
            SELECT department, COUNT(*) AS user_count
            FROM mart.auth_users
            GROUP BY department
            ORDER BY user_count DESC
            """
        )
    ).mappings().all()
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "user_count": int(user_count or 0),
        "by_department": [dict(r) for r in rows],
    }
