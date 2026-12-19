"""PySpark: join cross-service extracts into mart.* merged tables."""

import logging
from typing import TypeAlias

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

logger = logging.getLogger(__name__)

DomainFrames: TypeAlias = dict[str, dict[str, DataFrame]]


def _table(frames: DomainFrames, schema: str, table: str) -> DataFrame:
    try:
        return frames[schema][table]
    except KeyError as exc:
        raise KeyError(f"Missing extracted table {schema}.{table}") from exc


def build_auth_users(frames: DomainFrames) -> DataFrame:
    return _table(frames, "auth", "users")


def build_production_waste(frames: DomainFrames) -> DataFrame:
    return _table(frames, "production", "waste")


def build_purchasing_enriched(frames: DomainFrames) -> DataFrame:
    p = _table(frames, "purchase", "purchasing").alias("p")
    rm = _table(frames, "purchase", "raw_materials").alias("rm")
    pr = _table(frames, "purchase", "providers").alias("pr")
    pu = _table(frames, "purchase", "purchasers").alias("pu")

    return (
        p.join(rm, F.col("p.raw_material_id") == F.col("rm.raw_material_id"), "left")
        .join(pr, F.col("p.provider_id") == F.col("pr.provider_id"), "left")
        .join(pu, F.col("p.purchaser_id") == F.col("pu.purchaser_id"), "left")
        .select(
            F.col("p.operation_id"),
            F.col("p.raw_material_id"),
            F.col("rm.raw_material_name"),
            F.col("rm.raw_material_label"),
            F.col("rm.barcode"),
            F.col("p.provider_id"),
            F.col("pr.first_name").alias("provider_first_name"),
            F.col("pr.last_name").alias("provider_last_name"),
            F.col("pr.company_name").alias("provider_company"),
            F.col("p.purchaser_id"),
            F.col("pu.first_name").alias("purchaser_first_name"),
            F.col("pu.last_name").alias("purchaser_last_name"),
            F.col("p.quantity"),
            F.col("p.unit_price"),
            (F.col("p.quantity") * F.col("p.unit_price")).alias("line_total"),
            F.col("p.status"),
            F.col("p.notes"),
            F.col("p.expiration_date"),
            F.col("p.inventory_notification_id"),
            F.col("p.inventory_notification_status"),
            F.col("p.inventory_id"),
            F.col("p.created_by"),
            F.col("p.created_at"),
            F.col("p.updated_at"),
        )
    )


def build_inventory_enriched(frames: DomainFrames) -> DataFrame:
    inv = _table(frames, "inventory", "inventory").alias("i")
    rm = _table(frames, "purchase", "raw_materials").alias("rm")

    return (
        inv.join(rm, F.col("i.raw_material_id") == F.col("rm.raw_material_id"), "left")
        .select(
            F.col("i.id").alias("inventory_id"),
            F.col("i.raw_material_id"),
            F.col("rm.raw_material_name"),
            F.col("rm.raw_material_label"),
            F.col("i.entry_date"),
            F.col("i.exit_date"),
            F.col("i.expiration_date"),
            F.col("i.quantity"),
            F.col("i.source_purchase_operation_id"),
            F.col("i.status"),
        )
    )


def build_inventory_notifications_enriched(frames: DomainFrames) -> DataFrame:
    n = _table(frames, "inventory", "inventory_notifications").alias("n")
    p = _table(frames, "purchase", "purchasing").alias("p")
    rm = _table(frames, "purchase", "raw_materials").alias("rm")
    pr = _table(frames, "purchase", "providers").alias("pr")
    u = _table(frames, "auth", "users").alias("u")

    joined = (
        n.join(p, F.col("n.purchase_operation_id") == F.col("p.operation_id"), "left")
        .join(rm, F.col("n.raw_material_id") == F.col("rm.raw_material_id"), "left")
        .join(pr, F.col("n.provider_id") == F.col("pr.provider_id"), "left")
        .join(u, F.col("n.validated_by_user_id") == F.col("u.user_id"), "left")
    )

    return joined.select(
        F.col("n.notification_id"),
        F.col("n.purchase_operation_id"),
        F.col("n.raw_material_id"),
        F.col("rm.raw_material_name"),
        F.col("n.quantity_claimed"),
        F.col("n.quantity_accepted"),
        F.col("n.provider_id"),
        F.trim(F.concat_ws(" ", F.col("pr.first_name"), F.col("pr.last_name"))).alias("provider_name"),
        F.col("n.unit_price"),
        F.col("p.status").alias("purchase_status"),
        F.col("n.status").alias("notification_status"),
        F.col("n.validated_by_user_id"),
        F.trim(F.concat_ws(" ", F.col("u.first_name"), F.col("u.last_name"))).alias("validator_name"),
        F.col("u.email").alias("validator_email"),
        F.col("n.received_at"),
        F.col("n.validated_at"),
        F.col("n.rejection_reason"),
        F.col("n.inventory_id"),
    )


def build_sales_enriched(frames: DomainFrames) -> DataFrame:
    s = _table(frames, "sales", "sales").alias("s")
    prod = _table(frames, "sales", "products").alias("prod")

    return (
        s.join(prod, F.col("s.product_id") == F.col("prod.product_id"), "left")
        .select(
            F.col("s.operation_id"),
            F.col("s.product_id"),
            F.col("prod.product_name"),
            F.col("prod.sku"),
            F.col("prod.final_product_id"),
            F.col("s.quantity"),
            F.col("s.price"),
            F.col("s.total_price"),
            F.col("s.operation_date"),
            F.col("s.status"),
        )
    )


def build_production_intermediary_enriched(frames: DomainFrames) -> DataFrame:
    ip = _table(frames, "production", "intermediary_products").alias("ip")
    rm = _table(frames, "purchase", "raw_materials").alias("rm")
    inv = _table(frames, "inventory", "inventory").alias("inv")

    return (
        ip.join(rm, F.col("ip.raw_material_id") == F.col("rm.raw_material_id"), "left")
        .join(inv, F.col("ip.inventory_id") == F.col("inv.id"), "left")
        .select(
            F.col("ip.intermediary_product_id"),
            F.col("ip.raw_material_id"),
            F.col("rm.raw_material_name"),
            F.col("ip.inventory_id"),
            F.col("inv.quantity").alias("inventory_quantity"),
            F.col("ip.intermediary_product_quantity"),
            F.col("ip.production_date"),
            F.col("ip.expiration_date"),
            F.col("ip.unit_cost"),
            F.col("ip.total_cost"),
        )
    )


def build_production_final_enriched(frames: DomainFrames) -> DataFrame:
    fp = _table(frames, "production", "final_products").alias("fp")
    rm = _table(frames, "purchase", "raw_materials").alias("rm")
    inv = _table(frames, "inventory", "inventory").alias("inv")

    return (
        fp.join(rm, F.col("fp.raw_material_id") == F.col("rm.raw_material_id"), "left")
        .join(inv, F.col("fp.inventory_id") == F.col("inv.id"), "left")
        .select(
            F.col("fp.final_product_id"),
            F.col("fp.raw_material_id"),
            F.col("rm.raw_material_name"),
            F.col("fp.inventory_id"),
            F.col("inv.quantity").alias("inventory_quantity"),
            F.col("fp.final_product_quantity"),
            F.col("fp.production_date"),
            F.col("fp.expiration_date"),
            F.col("fp.unit_cost"),
            F.col("fp.total_cost"),
        )
    )


def _supply_chain_columns(
    purchase_operation_id,
    inventory_id,
    raw_material_id,
    raw_material_name,
    purchase_quantity,
    purchase_unit_price,
    purchase_status,
    inventory_quantity,
    inventory_status,
    intermediary_product_id,
    final_product_id,
):
    return [
        purchase_operation_id.alias("purchase_operation_id"),
        F.coalesce(inventory_id, F.lit("")).alias("inventory_id"),
        raw_material_id.alias("raw_material_id"),
        raw_material_name.alias("raw_material_name"),
        purchase_quantity.alias("purchase_quantity"),
        purchase_unit_price.alias("purchase_unit_price"),
        purchase_status.alias("purchase_status"),
        inventory_quantity.alias("inventory_quantity"),
        inventory_status.alias("inventory_status"),
        F.coalesce(intermediary_product_id, F.lit("")).alias("intermediary_product_id"),
        F.coalesce(final_product_id, F.lit("")).alias("final_product_id"),
    ]


def build_supply_chain(frames: DomainFrames) -> DataFrame:
    pe = build_purchasing_enriched(frames).alias("pe")
    ie = build_inventory_enriched(frames).alias("ie")
    inter = _table(frames, "production", "intermediary_products").alias("inter")
    final = _table(frames, "production", "final_products").alias("final")

    base = pe.join(
        ie,
        F.col("pe.operation_id") == F.col("ie.source_purchase_operation_id"),
        "left",
    )

    common_pe = (
        F.col("pe.operation_id"),
        F.col("ie.inventory_id"),
        F.col("pe.raw_material_id"),
        F.col("pe.raw_material_name"),
        F.col("pe.quantity"),
        F.col("pe.unit_price"),
        F.col("pe.status"),
        F.col("ie.quantity"),
        F.col("ie.status"),
    )

    via_inter = (
        base.filter(F.col("ie.inventory_id").isNotNull())
        .join(inter, F.col("ie.inventory_id") == F.col("inter.inventory_id"), "inner")
        .select(
            _supply_chain_columns(
                *common_pe,
                F.col("inter.intermediary_product_id"),
                F.lit(None),
            )
        )
    )

    via_final = (
        base.filter(F.col("ie.inventory_id").isNotNull())
        .join(final, F.col("ie.inventory_id") == F.col("final.inventory_id"), "inner")
        .select(
            _supply_chain_columns(
                *common_pe,
                F.lit(None),
                F.col("final.final_product_id"),
            )
        )
    )

    production_keys = via_inter.select(
        F.col("purchase_operation_id"),
        F.col("inventory_id"),
    ).unionByName(
        via_final.select(
            F.col("purchase_operation_id"),
            F.col("inventory_id"),
        )
    )

    inventory_only = (
        base.filter(F.col("ie.inventory_id").isNotNull())
        .join(
            production_keys.alias("prod"),
            (F.col("pe.operation_id") == F.col("prod.purchase_operation_id"))
            & (F.col("ie.inventory_id") == F.col("prod.inventory_id")),
            "left_anti",
        )
        .select(
            _supply_chain_columns(
                *common_pe,
                F.lit(None),
                F.lit(None),
            )
        )
    )

    purchase_only = base.filter(F.col("ie.inventory_id").isNull()).select(
        _supply_chain_columns(
            *common_pe,
            F.lit(None),
            F.lit(None),
        )
    )

    return (
        via_inter.unionByName(via_final)
        .unionByName(inventory_only)
        .unionByName(purchase_only)
        .dropDuplicates(
            ["purchase_operation_id", "inventory_id", "intermediary_product_id", "final_product_id"]
        )
    )


def build_all_marts(frames: DomainFrames) -> dict[str, DataFrame]:
    logger.info("Building merged mart tables from extracted service data")
    return {
        "auth_users": build_auth_users(frames),
        "purchasing_enriched": build_purchasing_enriched(frames),
        "inventory_enriched": build_inventory_enriched(frames),
        "inventory_notifications_enriched": build_inventory_notifications_enriched(frames),
        "sales_enriched": build_sales_enriched(frames),
        "production_intermediary_enriched": build_production_intermediary_enriched(frames),
        "production_final_enriched": build_production_final_enriched(frames),
        "production_waste": build_production_waste(frames),
        "supply_chain": build_supply_chain(frames),
    }
