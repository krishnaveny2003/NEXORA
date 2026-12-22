from api.app.db.session import MongoAnalyticsSession

NO_DATA_HINT = "No ERP source documents are available in MongoDB yet."


def latest_pipeline_run_id(db: MongoAnalyticsSession) -> str | None:
    record = db.collection("analytics", "pipeline_runs").find_one(
        {"status": "success"}, sort=[("finished_at", -1)]
    )
    return record.get("pipeline_run_id") if record else None


def analytics_data_available(db: MongoAnalyticsSession) -> bool:
    for domain, collection in (
        ("sales", "sales"),
        ("purchase", "purchasing"),
        ("inventory", "inventory"),
        ("production", "final_products"),
        ("auth", "users"),
    ):
        if db.collection(domain, collection).find_one({}, {"_id": 1}):
            return True
    return False
