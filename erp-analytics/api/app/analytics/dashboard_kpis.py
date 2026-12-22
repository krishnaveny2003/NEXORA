from api.app.analytics import (
    auth_kpis,
    inventory_kpis,
    production_kpis,
    purchase_kpis,
    sales_kpis,
)
from api.app.db.queries import latest_pipeline_run_id
from api.app.db.session import MongoAnalyticsSession


def dashboard_overview(db: MongoAnalyticsSession) -> dict:
    domains = {
        "auth": ("auth", "users"),
        "purchase": ("purchase", "purchasing"),
        "inventory": ("inventory", "inventory"),
        "production": ("production", "final_products"),
        "sales": ("sales", "sales"),
    }
    counts = [
        {"source_domain": name, "fact_count": db.collection(domain, collection).count_documents({})}
        for name, (domain, collection) in domains.items()
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "facts_by_domain": counts,
        "sales": sales_kpis.sales_summary(db),
        "purchase": purchase_kpis.purchase_summary(db),
        "inventory": inventory_kpis.inventory_summary(db),
        "production": production_kpis.production_summary(db),
    }
