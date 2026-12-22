from api.app.db.queries import NO_DATA_HINT, latest_pipeline_run_id
from api.app.db.session import MongoAnalyticsSession


def _recorded_sales(db: MongoAnalyticsSession) -> list[dict]:
    return db.documents("sales", "sales")


def sales_summary(db: MongoAnalyticsSession) -> dict:
    sales = _recorded_sales(db)
    if not sales:
        return {
            "pipeline_run_id": None,
            "has_data": False,
            "message": NO_DATA_HINT,
            "total_revenue": 0.0,
            "sale_count": 0,
            "total_quantity": 0.0,
            "avg_order_value": 0.0,
        }
    valid = [sale for sale in sales if sale.get("status", "recorded") == "recorded"]
    revenue = sum(float(sale.get("total_price") or 0) for sale in valid)
    quantity = sum(float(sale.get("quantity") or 0) for sale in valid)
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": bool(valid),
        "message": None,
        "total_revenue": revenue,
        "sale_count": len(valid),
        "total_quantity": quantity,
        "avg_order_value": revenue / len(valid) if valid else 0.0,
    }


def sales_by_product(db: MongoAnalyticsSession) -> list[dict]:
    products = {str(item.get("product_id")): item for item in db.documents("sales", "products")}
    grouped: dict[str, dict] = {}
    for sale in _recorded_sales(db):
        if sale.get("status", "recorded") != "recorded":
            continue
        product_id = str(sale.get("product_id") or "")
        product = products.get(product_id, {})
        row = grouped.setdefault(
            product_id,
            {
                "product_id": product_id,
                "product_name": product.get("product_name"),
                "sale_count": 0,
                "revenue": 0.0,
                "quantity_sold": 0.0,
            },
        )
        row["sale_count"] += 1
        row["revenue"] += float(sale.get("total_price") or 0)
        row["quantity_sold"] += float(sale.get("quantity") or 0)
    return sorted(grouped.values(), key=lambda row: row["revenue"], reverse=True)
