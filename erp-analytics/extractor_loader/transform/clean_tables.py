"""PySpark transforms: cast IDs to string, drop sensitive / heavy columns."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

UUID_COLUMNS: dict[str, list[str]] = {
    "auth.users": ["user_id"],
    "purchase.raw_materials": ["raw_material_id"],
    "purchase.providers": ["provider_id"],
    "purchase.purchasers": ["purchaser_id"],
    "purchase.purchase_invoices": ["purchase_invoice_id"],
    "purchase.purchasing": [
        "operation_id",
        "raw_material_id",
        "provider_id",
        "purchase_invoice_id",
        "purchaser_id",
        "inventory_notification_id",
        "inventory_id",
    ],
    "inventory.inventory": ["id", "raw_material_id", "source_purchase_operation_id"],
    "inventory.inventory_notifications": [
        "notification_id",
        "purchase_operation_id",
        "raw_material_id",
        "provider_id",
        "validated_by_user_id",
        "inventory_id",
    ],
    "inventory.inventory_history": ["log_inventory_id", "inventory_id", "reference_id"],
    "production.intermediary_products": ["intermediary_product_id", "raw_material_id", "inventory_id"],
    "production.intermediary_history": ["log_intermediary_id", "intermediary_product_id"],
    "production.final_products": ["final_product_id", "raw_material_id", "inventory_id"],
    "production.final_history": ["log_final_id", "final_product_id"],
    "production.waste": ["waste_id", "intermediary_product_id", "final_product_id"],
    "sales.products": ["product_id", "final_product_id"],
    "sales.product_prices": ["product_price_id", "product_id"],
    "sales.sales": ["operation_id", "product_id"],
}


def _cast_columns(df: DataFrame, columns: list[str]) -> DataFrame:
    for col in columns:
        if col in df.columns:
            df = df.withColumn(col, F.col(col).cast("string"))
    return df


def clean_table(qualified_name: str, df: DataFrame) -> DataFrame:
    columns = UUID_COLUMNS.get(qualified_name, [])
    return _cast_columns(df, columns)


def clean_domain(tables: dict[str, DataFrame], schema: str) -> dict[str, DataFrame]:
    return {
        table: clean_table(f"{schema}.{table}", df)
        for table, df in tables.items()
    }
