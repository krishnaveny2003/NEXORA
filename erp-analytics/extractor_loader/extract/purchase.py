from datetime import datetime

from pyspark.sql import DataFrame, SparkSession

from extractor_loader.db.source_connections import SourceConnections
from extractor_loader.extract._base import read_query


def extract_purchase(
    spark: SparkSession,
    connections: SourceConnections | None = None,
    since: datetime | None = None,
) -> dict[str, DataFrame]:
    connections = connections or SourceConnections()

    since_clause = ""
    if since is not None:
        since_iso = since.strftime("%Y-%m-%dT%H:%M:%S%z")
        since_clause = f"WHERE updated_at >= '{since_iso}'"

    return {
        "raw_materials": read_query(
            spark,
            connections,
            "purchase",
            "SELECT raw_material_id, raw_material_label, raw_material_name, barcode, expiration_date FROM raw_materials",
        ),
        "providers": read_query(
            spark,
            connections,
            "purchase",
            """
            SELECT provider_id, first_name, last_name, company_name, email, phone, address, vat_number, iban
            FROM providers
            """,
        ),
        "purchasers": read_query(
            spark,
            connections,
            "purchase",
            "SELECT purchaser_id, first_name, last_name FROM purchasers",
        ),
        "purchase_invoices": read_query(
            spark,
            connections,
            "purchase",
            """
            SELECT purchase_invoice_id, (purchase_invoice_image IS NOT NULL) AS has_invoice_image
            FROM purchase_invoices
            """,
        ),
        "purchasing": read_query(
            spark,
            connections,
            "purchase",
            f"""
            SELECT
                operation_id, raw_material_id, provider_id, purchase_invoice_id, purchaser_id,
                quantity, unit_price, status::text AS status, notes, expiration_date,
                inventory_notification_id, inventory_notification_status, inventory_id,
                created_by, created_at, updated_at
            FROM purchasing
            {since_clause}
            """,
        ),
    }
