from datetime import datetime

from pyspark.sql import DataFrame, SparkSession

from extractor_loader.db.source_connections import SourceConnections
from extractor_loader.extract._base import read_query


def extract_sales(
    spark: SparkSession,
    connections: SourceConnections | None = None,
    since: datetime | None = None,
) -> dict[str, DataFrame]:
    connections = connections or SourceConnections()

    sales_since = ""
    if since is not None:
        since_iso = since.strftime("%Y-%m-%dT%H:%M:%S%z")
        sales_since = f"WHERE operation_date >= '{since_iso}'"

    return {
        "products": read_query(
            spark,
            connections,
            "sales",
            "SELECT product_id, product_name, sku, final_product_id FROM products",
        ),
        "product_prices": read_query(
            spark,
            connections,
            "sales",
            "SELECT product_price_id, product_id, price, currency, created_at FROM product_prices",
        ),
        "sales": read_query(
            spark,
            connections,
            "sales",
            f"""
            SELECT operation_id, product_id, quantity, price, total_price, operation_date,
                   status::text AS status
            FROM sales
            {sales_since}
            """,
        ),
    }
