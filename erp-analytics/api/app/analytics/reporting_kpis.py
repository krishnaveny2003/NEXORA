"""Chart-oriented aggregations for frontend reporting (line, bar, pie charts)."""

from typing import Literal

from sqlalchemy import text
from sqlalchemy.orm import Session

from api.app.db.queries import NO_DATA_HINT, analytics_data_available, latest_pipeline_run_id

Granularity = Literal["day", "week", "month"]
_VALID_GRANULARITY = frozenset({"day", "week", "month"})


def _granularity(value: str) -> Granularity:
    return value if value in _VALID_GRANULARITY else "month"


def _period_label(period) -> str:
    return period.isoformat() if hasattr(period, "isoformat") else str(period)


def _empty_time_series(granularity: str) -> dict:
    return {
        "pipeline_run_id": None,
        "has_data": False,
        "message": NO_DATA_HINT,
        "granularity": granularity,
        "points": [],
    }


def _empty_category() -> dict:
    return {
        "pipeline_run_id": None,
        "has_data": False,
        "message": NO_DATA_HINT,
        "points": [],
    }


def _empty_multi_series(granularity: str) -> dict:
    return {
        "pipeline_run_id": None,
        "has_data": False,
        "message": NO_DATA_HINT,
        "granularity": granularity,
        "series": [],
    }


def sales_revenue_trend(db: Session, granularity: str = "month") -> dict:
    g = _granularity(granularity)
    if not analytics_data_available(db):
        return _empty_time_series(g)
    rows = db.execute(
        text(
            f"""
            SELECT
                date_trunc('{g}', operation_date)::date AS period,
                COALESCE(SUM(total_price), 0) AS value,
                COUNT(*)::int AS count
            FROM mart.sales_enriched
            GROUP BY 1
            ORDER BY 1
            """
        )
    ).mappings().all()
    points = [
        {
            "period": _period_label(r["period"]),
            "value": float(r["value"]),
            "count": int(r["count"]),
        }
        for r in rows
    ]

    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "granularity": g,
        "points": points,
    }


def sales_top_products(db: Session, limit: int = 10) -> dict:
    if not analytics_data_available(db):
        return _empty_category()
    rows = db.execute(
        text(
            """
            SELECT
                COALESCE(product_name, product_id, 'Unknown') AS label,
                COALESCE(SUM(total_price), 0) AS value,
                COUNT(*)::int AS count
            FROM mart.sales_enriched
            GROUP BY product_id, product_name
            ORDER BY value DESC
            LIMIT :limit
            """
        ),
        {"limit": limit},
    ).mappings().all()
    points = [
        {"label": r["label"], "value": float(r["value"]), "count": int(r["count"])}
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "points": points,
    }


def purchase_spend_trend(db: Session, granularity: str = "month") -> dict:
    g = _granularity(granularity)
    if not analytics_data_available(db):
        return _empty_time_series(g)
    rows = db.execute(
        text(
            f"""
            SELECT
                date_trunc('{g}', created_at)::date AS period,
                COALESCE(SUM(line_total), 0) AS value,
                COUNT(*)::int AS count
            FROM mart.purchasing_enriched
            GROUP BY 1
            ORDER BY 1
            """
        )
    ).mappings().all()
    points = [
        {
            "period": _period_label(r["period"]),
            "value": float(r["value"]),
            "count": int(r["count"]),
        }
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "granularity": g,
        "points": points,
    }


def purchase_by_status_chart(db: Session) -> dict:
    if not analytics_data_available(db):
        return _empty_category()
    rows = db.execute(
        text(
            """
            SELECT
                COALESCE(status, 'unknown') AS label,
                COALESCE(SUM(line_total), 0) AS value,
                COUNT(*)::int AS count
            FROM mart.purchasing_enriched
            GROUP BY status
            ORDER BY count DESC
            """
        )
    ).mappings().all()
    points = [
        {"label": r["label"], "value": float(r["value"]), "count": int(r["count"])}
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "points": points,
    }


def purchase_top_providers(db: Session, limit: int = 10) -> dict:
    if not analytics_data_available(db):
        return _empty_category()
    rows = db.execute(
        text(
            """
            SELECT
                COALESCE(
                    NULLIF(TRIM(CONCAT(provider_first_name, ' ', provider_last_name)), ''),
                    provider_company,
                    provider_id,
                    'Unknown'
                ) AS label,
                COALESCE(SUM(line_total), 0) AS value,
                COUNT(*)::int AS count
            FROM mart.purchasing_enriched
            GROUP BY provider_id, provider_first_name, provider_last_name, provider_company
            ORDER BY value DESC
            LIMIT :limit
            """
        ),
        {"limit": limit},
    ).mappings().all()
    points = [
        {"label": r["label"], "value": float(r["value"]), "count": int(r["count"])}
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "points": points,
    }


def purchase_top_raw_materials(db: Session, limit: int = 10) -> dict:
    if not analytics_data_available(db):
        return _empty_category()
    rows = db.execute(
        text(
            """
            SELECT
                COALESCE(raw_material_name, raw_material_id, 'Unknown') AS label,
                COALESCE(SUM(line_total), 0) AS value,
                COUNT(*)::int AS count
            FROM mart.purchasing_enriched
            GROUP BY raw_material_id, raw_material_name
            ORDER BY value DESC
            LIMIT :limit
            """
        ),
        {"limit": limit},
    ).mappings().all()
    points = [
        {"label": r["label"], "value": float(r["value"]), "count": int(r["count"])}
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "points": points,
    }


def inventory_by_status_chart(db: Session) -> dict:
    if not analytics_data_available(db):
        return _empty_category()
    rows = db.execute(
        text(
            """
            SELECT
                COALESCE(status, 'unknown') AS label,
                COALESCE(SUM(quantity), 0) AS value,
                COUNT(*)::int AS count
            FROM mart.inventory_enriched
            GROUP BY status
            ORDER BY value DESC
            """
        )
    ).mappings().all()
    points = [
        {"label": r["label"], "value": float(r["value"]), "count": int(r["count"])}
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "points": points,
    }


def inventory_stock_by_material(db: Session, limit: int = 15) -> dict:
    if not analytics_data_available(db):
        return _empty_category()
    rows = db.execute(
        text(
            """
            SELECT
                COALESCE(raw_material_name, raw_material_id, 'Unknown') AS label,
                COALESCE(SUM(quantity), 0) AS value,
                COUNT(*)::int AS count
            FROM mart.inventory_enriched
            GROUP BY raw_material_id, raw_material_name
            ORDER BY value DESC
            LIMIT :limit
            """
        ),
        {"limit": limit},
    ).mappings().all()
    points = [
        {"label": r["label"], "value": float(r["value"]), "count": int(r["count"])}
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "points": points,
    }


def production_output_trend(db: Session, granularity: str = "month") -> dict:
    g = _granularity(granularity)
    if not analytics_data_available(db):
        return _empty_multi_series(g)

    def _series(name: str, table: str) -> dict:
        rows = db.execute(
            text(
                f"""
                SELECT
                    date_trunc('{g}', production_date)::date AS period,
                    COUNT(*)::float AS value
                FROM mart.{table}
                WHERE production_date IS NOT NULL
                GROUP BY 1
                ORDER BY 1
                """
            )
        ).mappings().all()
        return {
            "name": name,
            "points": [
                {"period": _period_label(r["period"]), "value": float(r["value"])}
                for r in rows
            ],
        }

    series = [
        _series("intermediary", "production_intermediary_enriched"),
        _series("final", "production_final_enriched"),
    ]
    has_data = any(s["points"] for s in series)
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": has_data,
        "message": None,
        "granularity": g,
        "series": series,
    }


def production_cost_trend(db: Session, granularity: str = "month") -> dict:
    g = _granularity(granularity)
    if not analytics_data_available(db):
        return _empty_time_series(g)
    rows = db.execute(
        text(
            f"""
            SELECT period, COALESCE(SUM(cost), 0) AS value, COUNT(*)::int AS count
            FROM (
                SELECT
                    date_trunc('{g}', production_date)::date AS period,
                    total_cost AS cost
                FROM mart.production_intermediary_enriched
                WHERE production_date IS NOT NULL
                UNION ALL
                SELECT
                    date_trunc('{g}', production_date)::date AS period,
                    total_cost AS cost
                FROM mart.production_final_enriched
                WHERE production_date IS NOT NULL
            ) combined
            GROUP BY period
            ORDER BY period
            """
        )
    ).mappings().all()
    points = [
        {
            "period": _period_label(r["period"]),
            "value": float(r["value"]),
            "count": int(r["count"]),
        }
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "granularity": g,
        "points": points,
    }


def supply_chain_list(db: Session, limit: int = 50) -> dict:
    if not analytics_data_available(db):
        return {"has_data": False, "message": NO_DATA_HINT, "items": []}
    rows = db.execute(
        text(
            """
            SELECT
                sc.purchase_operation_id,
                sc.raw_material_name,
                sc.purchase_status,
                COUNT(DISTINCT NULLIF(sc.inventory_id, ''))          AS lot_count,
                COUNT(DISTINCT NULLIF(sc.intermediary_product_id, '')) AS intermediary_count,
                COUNT(DISTINCT NULLIF(sc.final_product_id, ''))       AS final_count,
                pe.created_at AS purchase_date
            FROM mart.supply_chain sc
            LEFT JOIN mart.purchasing_enriched pe
                ON pe.operation_id = sc.purchase_operation_id
            GROUP BY
                sc.purchase_operation_id, sc.raw_material_name,
                sc.purchase_status, pe.created_at
            ORDER BY pe.created_at DESC NULLS LAST
            LIMIT :limit
            """
        ),
        {"limit": limit},
    ).mappings().all()
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(rows) > 0,
        "items": [dict(r) for r in rows],
    }


_SUPPLY_CHAIN_SELECT = """
            SELECT
                sc.purchase_operation_id,
                sc.inventory_id,
                sc.raw_material_id,
                sc.raw_material_name,
                sc.purchase_quantity,
                sc.purchase_unit_price,
                sc.purchase_status,
                sc.inventory_quantity,
                sc.inventory_status,
                sc.intermediary_product_id,
                sc.final_product_id,
                pe.provider_first_name,
                pe.provider_last_name,
                pe.provider_company,
                pe.created_at      AS purchase_date,
                ie.entry_date      AS inventory_entry,
                ie.expiration_date AS lot_expiry
            FROM mart.supply_chain sc
            LEFT JOIN mart.purchasing_enriched pe
                ON pe.operation_id = sc.purchase_operation_id
            LEFT JOIN mart.inventory_enriched ie
                ON ie.inventory_id = sc.inventory_id
"""


def supply_chain_trace(db: Session, purchase_operation_id: str) -> dict:
    if not analytics_data_available(db):
        return {
            "has_data": False,
            "message": NO_DATA_HINT,
            "purchase_operation_id": purchase_operation_id,
            "chain": [],
        }
    rows = db.execute(
        text(
            f"""
            {_SUPPLY_CHAIN_SELECT}
            WHERE sc.purchase_operation_id = :op_id
            ORDER BY ie.entry_date NULLS LAST
            """
        ),
        {"op_id": purchase_operation_id},
    ).mappings().all()
    chain = [dict(r) for r in rows]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(chain) > 0,
        "purchase_operation_id": purchase_operation_id,
        "chain": chain,
    }


def supply_chain_by_inventory(db: Session, inventory_id: str) -> dict:
    """Lot genealogy: resolve supply chain from an inventory lot id."""
    if not analytics_data_available(db):
        return {
            "has_data": False,
            "message": NO_DATA_HINT,
            "inventory_id": inventory_id,
            "purchase_operation_id": None,
            "chain": [],
        }
    rows = db.execute(
        text(
            f"""
            {_SUPPLY_CHAIN_SELECT}
            WHERE sc.inventory_id = :inv_id
            ORDER BY ie.entry_date NULLS LAST
            """
        ),
        {"inv_id": inventory_id},
    ).mappings().all()
    chain = [dict(r) for r in rows]
    purchase_op = chain[0]["purchase_operation_id"] if chain else None
    if not chain:
        # Fallback: lot exists with source purchase but not yet in supply_chain mart
        row = db.execute(
            text(
                """
                SELECT source_purchase_operation_id
                FROM mart.inventory_enriched
                WHERE inventory_id = :inv_id
                LIMIT 1
                """
            ),
            {"inv_id": inventory_id},
        ).mappings().first()
        if row and row["source_purchase_operation_id"]:
            return supply_chain_trace(db, row["source_purchase_operation_id"])
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(chain) > 0,
        "inventory_id": inventory_id,
        "purchase_operation_id": purchase_op,
        "chain": chain,
    }


def margin_pnl_trend(db: Session, granularity: str = "month") -> dict:
    """Sales revenue − purchase spend − production cost by period."""
    g = _granularity(granularity)
    if not analytics_data_available(db):
        return _empty_time_series(g)
    rows = db.execute(
        text(
            f"""
            WITH sales_buckets AS (
                SELECT
                    date_trunc('{g}', operation_date)::date AS period,
                    COALESCE(SUM(total_price), 0) AS sales_revenue
                FROM mart.sales_enriched
                GROUP BY 1
            ),
            purchase_buckets AS (
                SELECT
                    date_trunc('{g}', created_at)::date AS period,
                    COALESCE(SUM(line_total), 0) AS purchase_spend
                FROM mart.purchasing_enriched
                GROUP BY 1
            ),
            production_buckets AS (
                SELECT period, COALESCE(SUM(cost), 0) AS production_cost
                FROM (
                    SELECT date_trunc('{g}', production_date)::date AS period, total_cost AS cost
                    FROM mart.production_intermediary_enriched
                    WHERE production_date IS NOT NULL
                    UNION ALL
                    SELECT date_trunc('{g}', production_date)::date AS period, total_cost AS cost
                    FROM mart.production_final_enriched
                    WHERE production_date IS NOT NULL
                ) combined
                GROUP BY period
            ),
            periods AS (
                SELECT period FROM sales_buckets
                UNION SELECT period FROM purchase_buckets
                UNION SELECT period FROM production_buckets
            )
            SELECT
                p.period,
                COALESCE(s.sales_revenue, 0) AS sales_revenue,
                COALESCE(pu.purchase_spend, 0) AS purchase_spend,
                COALESCE(pr.production_cost, 0) AS production_cost,
                COALESCE(s.sales_revenue, 0)
                    - COALESCE(pu.purchase_spend, 0)
                    - COALESCE(pr.production_cost, 0) AS margin
            FROM periods p
            LEFT JOIN sales_buckets s ON s.period = p.period
            LEFT JOIN purchase_buckets pu ON pu.period = p.period
            LEFT JOIN production_buckets pr ON pr.period = p.period
            ORDER BY p.period
            """
        )
    ).mappings().all()
    points = [
        {
            "period": _period_label(r["period"]),
            "value": float(r["margin"]),
            "sales_revenue": float(r["sales_revenue"]),
            "purchase_spend": float(r["purchase_spend"]),
            "production_cost": float(r["production_cost"]),
            "margin": float(r["margin"]),
            "margin_pct": (
                round(float(r["margin"]) / float(r["sales_revenue"]) * 100.0, 2)
                if float(r["sales_revenue"])
                else None
            ),
            "count": 1,
        }
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "granularity": g,
        "points": points,
    }


def reorder_alerts(db: Session, alert_level: str | None = None) -> dict:
    if not analytics_data_available(db):
        return {"has_data": False, "message": NO_DATA_HINT, "alerts": [], "critical_count": 0, "warning_count": 0}
    valid_levels = {"critical", "warning", "ok", "no_consumption_data"}
    where = "WHERE alert_level = :level" if alert_level in valid_levels else ""
    params: dict = {"level": alert_level} if where else {}
    rows = db.execute(
        text(
            f"SELECT * FROM mart.reorder_alerts {where} ORDER BY days_until_stockout NULLS LAST"
        ),
        params,
    ).mappings().all()
    items = [dict(r) for r in rows]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(items) > 0,
        "alerts": items,
        "critical_count": sum(1 for r in items if r["alert_level"] == "critical"),
        "warning_count": sum(1 for r in items if r["alert_level"] == "warning"),
    }


def cost_drift_report(db: Session, threshold_pct: float = 10.0) -> dict:
    if not analytics_data_available(db):
        return {"has_data": False, "message": NO_DATA_HINT, "threshold_pct": threshold_pct, "drifted": []}
    rows = db.execute(
        text(
            """
            WITH monthly_prices AS (
                SELECT
                    raw_material_id,
                    raw_material_name,
                    date_trunc('month', created_at)::date AS month,
                    AVG(unit_price)      AS avg_price,
                    COUNT(*)::int        AS order_count
                FROM mart.purchasing_enriched
                WHERE unit_price IS NOT NULL AND created_at IS NOT NULL
                GROUP BY raw_material_id, raw_material_name, 3
            ),
            with_prev AS (
                SELECT *,
                    LAG(avg_price) OVER (PARTITION BY raw_material_id ORDER BY month) AS prev_avg_price,
                    LAG(month)     OVER (PARTITION BY raw_material_id ORDER BY month) AS prev_month
                FROM monthly_prices
            ),
            latest AS (
                SELECT DISTINCT ON (raw_material_id) *
                FROM with_prev
                WHERE prev_avg_price IS NOT NULL
                ORDER BY raw_material_id, month DESC
            )
            SELECT
                raw_material_id,
                raw_material_name,
                month                                                   AS current_month,
                prev_month,
                ROUND(avg_price::numeric, 4)                           AS current_avg_price,
                ROUND(prev_avg_price::numeric, 4)                      AS prev_avg_price,
                ROUND(((avg_price - prev_avg_price)
                    / NULLIF(prev_avg_price, 0) * 100)::numeric, 2)   AS pct_change,
                order_count
            FROM latest
            WHERE ((avg_price - prev_avg_price) / NULLIF(prev_avg_price, 0) * 100) > :threshold
            ORDER BY pct_change DESC
            """
        ),
        {"threshold": threshold_pct},
    ).mappings().all()
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(rows) > 0,
        "threshold_pct": threshold_pct,
        "drifted": [dict(r) for r in rows],
    }


def dashboard_business_trend(db: Session, granularity: str = "month") -> dict:
    g = _granularity(granularity)
    if not analytics_data_available(db):
        return {
            "pipeline_run_id": None,
            "has_data": False,
            "message": NO_DATA_HINT,
            "granularity": g,
            "points": [],
        }
    rows = db.execute(
        text(
            f"""
            WITH sales_buckets AS (
                SELECT
                    date_trunc('{g}', operation_date)::date AS period,
                    COALESCE(SUM(total_price), 0) AS sales_revenue,
                    COUNT(*)::int AS sale_count
                FROM mart.sales_enriched
                GROUP BY 1
            ),
            purchase_buckets AS (
                SELECT
                    date_trunc('{g}', created_at)::date AS period,
                    COALESCE(SUM(line_total), 0) AS purchase_spend,
                    COUNT(*)::int AS purchase_count
                FROM mart.purchasing_enriched
                GROUP BY 1
            ),
            periods AS (
                SELECT period FROM sales_buckets
                UNION
                SELECT period FROM purchase_buckets
            )
            SELECT
                p.period,
                COALESCE(s.sales_revenue, 0) AS sales_revenue,
                COALESCE(pb.purchase_spend, 0) AS purchase_spend,
                COALESCE(s.sale_count, 0) AS sale_count,
                COALESCE(pb.purchase_count, 0) AS purchase_count
            FROM periods p
            LEFT JOIN sales_buckets s ON s.period = p.period
            LEFT JOIN purchase_buckets pb ON pb.period = p.period
            ORDER BY p.period
            """
        )
    ).mappings().all()
    points = [
        {
            "period": _period_label(r["period"]),
            "sales_revenue": float(r["sales_revenue"]),
            "purchase_spend": float(r["purchase_spend"]),
            "sale_count": int(r["sale_count"]),
            "purchase_count": int(r["purchase_count"]),
        }
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "granularity": g,
        "points": points,
    }


def _growth_from_series(points: list[dict], value_key: str = "value") -> dict:
    """Compute MoM and YoY % from ordered time-series points."""
    if len(points) < 2:
        return {
            "latest_value": points[-1][value_key] if points else None,
            "previous_value": None,
            "mom_pct": None,
            "yoy_pct": None,
            "latest_period": points[-1]["period"] if points else None,
        }
    latest = points[-1]
    prev = points[-2]
    latest_v = float(latest[value_key])
    prev_v = float(prev[value_key])
    mom = ((latest_v - prev_v) / abs(prev_v) * 100.0) if prev_v else None
    yoy = None
    if len(points) >= 13:
        yoy_base = float(points[-13][value_key])
        yoy = ((latest_v - yoy_base) / abs(yoy_base) * 100.0) if yoy_base else None
    return {
        "latest_value": latest_v,
        "previous_value": prev_v,
        "mom_pct": round(mom, 2) if mom is not None else None,
        "yoy_pct": round(yoy, 2) if yoy is not None else None,
        "latest_period": latest["period"],
        "previous_period": prev["period"],
    }


def sales_growth(db: Session, granularity: str = "month") -> dict:
    """Revenue MoM / YoY growth from sales_enriched."""
    trend = sales_revenue_trend(db, granularity)
    growth = _growth_from_series(trend.get("points") or [])
    return {
        "pipeline_run_id": trend.get("pipeline_run_id"),
        "has_data": trend.get("has_data", False),
        "message": trend.get("message"),
        "granularity": trend.get("granularity"),
        **growth,
    }


def purchase_growth(db: Session, granularity: str = "month") -> dict:
    trend = purchase_spend_trend(db, granularity)
    growth = _growth_from_series(trend.get("points") or [])
    return {
        "pipeline_run_id": trend.get("pipeline_run_id"),
        "has_data": trend.get("has_data", False),
        "message": trend.get("message"),
        "granularity": trend.get("granularity"),
        **growth,
    }


def sales_aov_trend(db: Session, granularity: str = "month") -> dict:
    """Average order value by period."""
    g = _granularity(granularity)
    if not analytics_data_available(db):
        return _empty_time_series(g)
    rows = db.execute(
        text(
            f"""
            SELECT
                date_trunc('{g}', operation_date)::date AS period,
                CASE WHEN COUNT(*) = 0 THEN 0
                     ELSE COALESCE(SUM(total_price), 0) / COUNT(*)
                END AS value,
                COUNT(*)::int AS count
            FROM mart.sales_enriched
            GROUP BY 1
            ORDER BY 1
            """
        )
    ).mappings().all()
    points = [
        {
            "period": _period_label(r["period"]),
            "value": float(r["value"]),
            "count": int(r["count"]),
        }
        for r in rows
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": len(points) > 0,
        "message": None,
        "granularity": g,
        "points": points,
    }


def _concentration(db: Session, sql: str, params: dict | None = None) -> dict:
    if not analytics_data_available(db):
        return {
            "pipeline_run_id": None,
            "has_data": False,
            "message": NO_DATA_HINT,
            "hhi": None,
            "top1_share": None,
            "top3_share": None,
            "entity_count": 0,
            "total": 0.0,
            "top": [],
        }
    rows = db.execute(text(sql), params or {}).mappings().all()
    values = [float(r["value"]) for r in rows]
    total = sum(values)
    if total <= 0 or not values:
        return {
            "pipeline_run_id": latest_pipeline_run_id(db),
            "has_data": False,
            "message": NO_DATA_HINT,
            "hhi": None,
            "top1_share": None,
            "top3_share": None,
            "entity_count": 0,
            "total": 0.0,
            "top": [],
        }
    shares = [v / total for v in values]
    hhi = sum(s * s for s in shares) * 10000.0  # 0–10000 scale
    top = [
        {
            "label": r["label"],
            "value": float(r["value"]),
            "share_pct": round(float(r["value"]) / total * 100.0, 2),
        }
        for r in rows[:10]
    ]
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": True,
        "message": None,
        "hhi": round(hhi, 1),
        "top1_share": round(shares[0] * 100.0, 2) if shares else None,
        "top3_share": round(sum(shares[:3]) * 100.0, 2),
        "entity_count": len(values),
        "total": total,
        "top": top,
    }


def sales_product_concentration(db: Session) -> dict:
    """HHI / top-N share of revenue by product (Herfindahl)."""
    return _concentration(
        db,
        """
        SELECT
            COALESCE(NULLIF(TRIM(product_name), ''), product_id, 'Unknown') AS label,
            COALESCE(SUM(total_price), 0) AS value
        FROM mart.sales_enriched
        GROUP BY 1
        ORDER BY value DESC
        """,
    )


def purchase_provider_concentration(db: Session) -> dict:
    return _concentration(
        db,
        """
        SELECT
            COALESCE(
                NULLIF(TRIM(CONCAT(provider_first_name, ' ', provider_last_name)), ''),
                provider_company,
                provider_id,
                'Unknown'
            ) AS label,
            COALESCE(SUM(line_total), 0) AS value
        FROM mart.purchasing_enriched
        GROUP BY 1
        ORDER BY value DESC
        """,
    )


def inventory_coverage(db: Session) -> dict:
    """Days of cover / turns proxy from mart.reorder_alerts."""
    if not analytics_data_available(db):
        return {
            "pipeline_run_id": None,
            "has_data": False,
            "message": NO_DATA_HINT,
            "median_days_cover": None,
            "avg_days_cover": None,
            "implied_annual_turns": None,
            "materials_tracked": 0,
        }
    row = db.execute(
        text(
            """
            SELECT
                COUNT(*)::int AS materials_tracked,
                PERCENTILE_CONT(0.5) WITHIN GROUP (
                    ORDER BY days_until_stockout
                ) FILTER (WHERE days_until_stockout IS NOT NULL) AS median_days,
                AVG(days_until_stockout) FILTER (
                    WHERE days_until_stockout IS NOT NULL
                ) AS avg_days,
                SUM(total_on_hand) AS total_on_hand,
                SUM(daily_consumption_rate) AS total_daily_rate
            FROM mart.reorder_alerts
            """
        )
    ).mappings().first()
    median_days = float(row["median_days"]) if row and row["median_days"] is not None else None
    avg_days = float(row["avg_days"]) if row and row["avg_days"] is not None else None
    total_on_hand = float(row["total_on_hand"] or 0) if row else 0.0
    total_rate = float(row["total_daily_rate"] or 0) if row else 0.0
    turns = None
    if total_on_hand > 0 and total_rate > 0:
        turns = round((total_rate * 365.0) / total_on_hand, 2)
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": bool(row and row["materials_tracked"]),
        "message": None,
        "median_days_cover": round(median_days, 1) if median_days is not None else None,
        "avg_days_cover": round(avg_days, 1) if avg_days is not None else None,
        "implied_annual_turns": turns,
        "materials_tracked": int(row["materials_tracked"]) if row else 0,
        "total_on_hand": total_on_hand,
    }


def inventory_fill_rate(db: Session) -> dict:
    """Accepted / claimed qty from inventory notifications (receiving fill-rate proxy)."""
    if not analytics_data_available(db):
        return {
            "pipeline_run_id": None,
            "has_data": False,
            "message": NO_DATA_HINT,
            "fill_rate": None,
            "claimed_qty": 0.0,
            "accepted_qty": 0.0,
            "notification_count": 0,
        }
    row = db.execute(
        text(
            """
            SELECT
                COUNT(*)::int AS notification_count,
                COALESCE(SUM(quantity_claimed), 0) AS claimed_qty,
                COALESCE(SUM(quantity_accepted), 0) AS accepted_qty
            FROM mart.inventory_notifications_enriched
            WHERE LOWER(COALESCE(notification_status, '')) IN ('approved', 'rejected')
               OR quantity_accepted IS NOT NULL
            """
        )
    ).mappings().first()
    claimed = float(row["claimed_qty"]) if row else 0.0
    accepted = float(row["accepted_qty"]) if row else 0.0
    fill = (accepted / claimed) if claimed > 0 else None
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": bool(row and row["notification_count"]),
        "message": None,
        "fill_rate": round(fill, 4) if fill is not None else None,
        "fill_rate_pct": round(fill * 100.0, 2) if fill is not None else None,
        "claimed_qty": claimed,
        "accepted_qty": accepted,
        "notification_count": int(row["notification_count"]) if row else 0,
    }


def inventory_expiry_risk(db: Session) -> dict:
    """On-hand quantity / lots expiring within 7 and 30 days."""
    if not analytics_data_available(db):
        return {
            "pipeline_run_id": None,
            "has_data": False,
            "message": NO_DATA_HINT,
            "qty_7d": 0.0,
            "qty_30d": 0.0,
            "lots_7d": 0,
            "lots_30d": 0,
        }
    row = db.execute(
        text(
            """
            SELECT
                COALESCE(SUM(quantity) FILTER (
                    WHERE expiration_date IS NOT NULL
                      AND expiration_date <= NOW() + INTERVAL '7 days'
                      AND expiration_date >= NOW()
                ), 0) AS qty_7d,
                COALESCE(SUM(quantity) FILTER (
                    WHERE expiration_date IS NOT NULL
                      AND expiration_date <= NOW() + INTERVAL '30 days'
                      AND expiration_date >= NOW()
                ), 0) AS qty_30d,
                COUNT(*) FILTER (
                    WHERE expiration_date IS NOT NULL
                      AND expiration_date <= NOW() + INTERVAL '7 days'
                      AND expiration_date >= NOW()
                )::int AS lots_7d,
                COUNT(*) FILTER (
                    WHERE expiration_date IS NOT NULL
                      AND expiration_date <= NOW() + INTERVAL '30 days'
                      AND expiration_date >= NOW()
                )::int AS lots_30d
            FROM mart.inventory_enriched
            WHERE status IN ('released', 'in_use', 'quarantine')
            """
        )
    ).mappings().first()
    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": True,
        "message": None,
        "qty_7d": float(row["qty_7d"]) if row else 0.0,
        "qty_30d": float(row["qty_30d"]) if row else 0.0,
        "lots_7d": int(row["lots_7d"]) if row else 0,
        "lots_30d": int(row["lots_30d"]) if row else 0,
    }


def production_efficiency(db: Session, granularity: str = "month") -> dict:
    """Waste ratio + material yield proxy (output / inventory consumed)."""
    g = _granularity(granularity)
    empty = {
        "pipeline_run_id": None,
        "has_data": False,
        "message": NO_DATA_HINT,
        "granularity": g,
        "kpis": {
            "waste_cost": 0.0,
            "production_cost": 0.0,
            "waste_cost_ratio": None,
            "output_qty": 0.0,
            "input_qty": 0.0,
            "yield_pct": None,
        },
        "points": [],
    }
    if not analytics_data_available(db):
        return empty

    totals = db.execute(
        text(
            """
            SELECT
                (SELECT COALESCE(SUM(price), 0) FROM mart.production_waste) AS waste_cost,
                (
                    SELECT COALESCE(SUM(total_cost), 0) FROM (
                        SELECT total_cost FROM mart.production_intermediary_enriched
                        UNION ALL
                        SELECT total_cost FROM mart.production_final_enriched
                    ) c
                ) AS production_cost,
                (
                    SELECT COALESCE(SUM(qty), 0) FROM (
                        SELECT intermediary_product_quantity AS qty
                        FROM mart.production_intermediary_enriched
                        UNION ALL
                        SELECT final_product_quantity AS qty
                        FROM mart.production_final_enriched
                    ) o
                ) AS output_qty,
                (
                    SELECT COALESCE(SUM(qty), 0) FROM (
                        SELECT inventory_quantity AS qty
                        FROM mart.production_intermediary_enriched
                        UNION ALL
                        SELECT inventory_quantity AS qty
                        FROM mart.production_final_enriched
                    ) i
                ) AS input_qty
            """
        )
    ).mappings().first()

    waste_cost = float(totals["waste_cost"] or 0)
    prod_cost = float(totals["production_cost"] or 0)
    output_qty = float(totals["output_qty"] or 0)
    input_qty = float(totals["input_qty"] or 0)
    waste_ratio = (waste_cost / prod_cost) if prod_cost > 0 else None
    yield_pct = (output_qty / input_qty * 100.0) if input_qty > 0 else None

    points_rows = db.execute(
        text(
            f"""
            WITH output AS (
                SELECT period, SUM(out_qty) AS output_qty, SUM(in_qty) AS input_qty, SUM(cost) AS production_cost
                FROM (
                    SELECT
                        date_trunc('{g}', production_date)::date AS period,
                        intermediary_product_quantity AS out_qty,
                        inventory_quantity AS in_qty,
                        total_cost AS cost
                    FROM mart.production_intermediary_enriched
                    WHERE production_date IS NOT NULL
                    UNION ALL
                    SELECT
                        date_trunc('{g}', production_date)::date AS period,
                        final_product_quantity AS out_qty,
                        inventory_quantity AS in_qty,
                        total_cost AS cost
                    FROM mart.production_final_enriched
                    WHERE production_date IS NOT NULL
                ) x
                GROUP BY period
            )
            SELECT
                period,
                output_qty,
                input_qty,
                production_cost,
                CASE WHEN input_qty > 0 THEN output_qty / input_qty * 100.0 ELSE NULL END AS yield_pct
            FROM output
            ORDER BY period
            """
        )
    ).mappings().all()

    points = [
        {
            "period": _period_label(r["period"]),
            "output_qty": float(r["output_qty"]),
            "input_qty": float(r["input_qty"]),
            "production_cost": float(r["production_cost"]),
            "yield_pct": round(float(r["yield_pct"]), 2) if r["yield_pct"] is not None else None,
            "value": round(float(r["yield_pct"]), 2) if r["yield_pct"] is not None else 0.0,
            "count": 1,
        }
        for r in points_rows
    ]

    return {
        "pipeline_run_id": latest_pipeline_run_id(db),
        "has_data": prod_cost > 0 or output_qty > 0 or waste_cost > 0,
        "message": None,
        "granularity": g,
        "kpis": {
            "waste_cost": waste_cost,
            "production_cost": prod_cost,
            "waste_cost_ratio": round(waste_ratio, 4) if waste_ratio is not None else None,
            "waste_cost_ratio_pct": round(waste_ratio * 100.0, 2) if waste_ratio is not None else None,
            "output_qty": output_qty,
            "input_qty": input_qty,
            "yield_pct": round(yield_pct, 2) if yield_pct is not None else None,
        },
        "points": points,
    }


def business_correlation(db: Session, granularity: str = "month") -> dict:
    """Pearson correlation of sales_revenue vs purchase_spend over aligned periods."""
    trend = dashboard_business_trend(db, granularity)
    points = trend.get("points") or []
    xs = [float(p["sales_revenue"]) for p in points]
    ys = [float(p["purchase_spend"]) for p in points]
    n = len(xs)
    if n < 3:
        return {
            "pipeline_run_id": trend.get("pipeline_run_id"),
            "has_data": False,
            "message": "Need at least 3 periods for correlation.",
            "granularity": trend.get("granularity"),
            "pearson_r": None,
            "periods": n,
        }
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    den_x = sum((x - mean_x) ** 2 for x in xs) ** 0.5
    den_y = sum((y - mean_y) ** 2 for y in ys) ** 0.5
    r = (num / (den_x * den_y)) if den_x and den_y else None
    return {
        "pipeline_run_id": trend.get("pipeline_run_id"),
        "has_data": r is not None,
        "message": None,
        "granularity": trend.get("granularity"),
        "pearson_r": round(r, 4) if r is not None else None,
        "periods": n,
        "interpretation": (
            "strong positive" if r is not None and r >= 0.7
            else "moderate positive" if r is not None and r >= 0.4
            else "weak / none" if r is not None and r > -0.4
            else "inverse" if r is not None
            else None
        ),
    }
