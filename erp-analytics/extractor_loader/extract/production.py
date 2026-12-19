from datetime import datetime

from pyspark.sql import DataFrame, SparkSession

from extractor_loader.db.source_connections import SourceConnections
from extractor_loader.extract._base import read_query


def extract_production(
    spark: SparkSession,
    connections: SourceConnections | None = None,
    since: datetime | None = None,
) -> dict[str, DataFrame]:
    connections = connections or SourceConnections()

    prod_since = ""
    if since is not None:
        since_iso = since.strftime("%Y-%m-%dT%H:%M:%S%z")
        prod_since = f"WHERE production_date >= '{since_iso}'"

    return {
        "intermediary_products": read_query(
            spark,
            connections,
            "production",
            f"""
            SELECT intermediary_product_id, raw_material_id, inventory_id, production_date,
                   expiration_date, inventory_quantity, intermediary_product_quantity,
                   unit_cost, total_cost
            FROM intermediary_products
            {prod_since}
            """,
        ),
        "intermediary_history": read_query(
            spark,
            connections,
            "production",
            """
            SELECT log_intermediary_id, intermediary_product_id, exit_quantity,
                   current_quantity, previous_quantity, occurred_at
            FROM intermediary_history
            """,
        ),
        "final_products": read_query(
            spark,
            connections,
            "production",
            f"""
            SELECT final_product_id, raw_material_id, inventory_id, production_date,
                   expiration_date, inventory_quantity, final_product_quantity,
                   unit_cost, total_cost
            FROM final_products
            {prod_since}
            """,
        ),
        "final_history": read_query(
            spark,
            connections,
            "production",
            """
            SELECT log_final_id, final_product_id, exit_quantity, current_quantity,
                   previous_quantity, occurred_at
            FROM final_history
            """,
        ),
        "waste": read_query(
            spark,
            connections,
            "production",
            """
            SELECT waste_id, intermediary_product_id, final_product_id, quantity, price
            FROM waste
            """,
        ),
    }
