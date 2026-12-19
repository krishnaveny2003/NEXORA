from datetime import datetime

from pyspark.sql import DataFrame, SparkSession

from extractor_loader.db.source_connections import SourceConnections
from extractor_loader.extract._base import read_query


def extract_inventory(
    spark: SparkSession,
    connections: SourceConnections | None = None,
    since: datetime | None = None,
) -> dict[str, DataFrame]:
    connections = connections or SourceConnections()

    inv_since = ""
    notif_since = ""
    if since is not None:
        since_iso = since.strftime("%Y-%m-%dT%H:%M:%S%z")
        inv_since = f"WHERE entry_date >= '{since_iso}'"
        notif_since = f"WHERE updated_at >= '{since_iso}'"

    return {
        "inventory": read_query(
            spark,
            connections,
            "inventory",
            f"""
            SELECT id, raw_material_id, entry_date, exit_date, expiration_date, quantity,
                   source_purchase_operation_id, status::text AS status
            FROM inventory
            {inv_since}
            """,
        ),
        "inventory_notifications": read_query(
            spark,
            connections,
            "inventory",
            f"""
            SELECT notification_id, purchase_operation_id, raw_material_id, quantity_claimed,
                   provider_id, unit_price, purchase_notes, expiration_date, received_at,
                   status::text AS status, validated_by_user_id, validated_at, rejection_reason,
                   inventory_id, quantity_accepted, created_at, updated_at
            FROM inventory_notifications
            {notif_since}
            """,
        ),
        "inventory_history": read_query(
            spark,
            connections,
            "inventory",
            """
            SELECT log_inventory_id, inventory_id, exit_quantity, current_quantity,
                   previous_quantity, occurred_at, reference_type, reference_id
            FROM inventory_history
            """,
        ),
    }
