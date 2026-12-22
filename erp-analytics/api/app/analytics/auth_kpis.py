from api.app.db.queries import latest_pipeline_run_id
from api.app.db.session import MongoAnalyticsSession


def auth_summary(db: MongoAnalyticsSession) -> dict:
    users = db.documents("auth", "users")
    departments: dict[str, int] = {}
    roles: dict[str, int] = {}
    for user in users:
        department = user.get("department", "unknown")
        departments[department] = departments.get(department, 0) + 1
        role = user.get("role", "unknown")
        roles[role] = roles.get(role, 0) + 1
    return {
        "pipeline_run_id": latest_pipeline_run_id(db) if users else None,
        "user_count": len(users),
        "by_department": [
            {"department": name, "user_count": count}
            for name, count in sorted(departments.items(), key=lambda item: item[1], reverse=True)
        ],
        "by_role": [
            {"role": name, "user_count": count}
            for name, count in sorted(roles.items(), key=lambda item: item[1], reverse=True)
        ],
    }
