"""MongoDB-backed chart and operational reports."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from statistics import median
from typing import Literal

from api.app.db.queries import NO_DATA_HINT, latest_pipeline_run_id
from api.app.db.session import MongoAnalyticsSession

Granularity = Literal["day", "week", "month"]


def _docs(db, domain, name):
    return db.documents(domain, name)


def _meta(db, has_data):
    return {
        "pipeline_run_id": latest_pipeline_run_id(db) if has_data else None,
        "has_data": bool(has_data),
        "message": None if has_data else NO_DATA_HINT,
    }


def _dt(value):
    if isinstance(value, datetime):
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _period(value, granularity):
    dt = _dt(value)
    if dt is None:
        return None
    if granularity == "day":
        return dt.date().isoformat()
    if granularity == "week":
        return (dt.date() - timedelta(days=dt.weekday())).isoformat()
    return dt.date().replace(day=1).isoformat()


def _series(db, rows, date_key, value_fn, granularity):
    groups = defaultdict(lambda: {"value": 0.0, "count": 0})
    for row in rows:
        period = _period(row.get(date_key), granularity)
        if period is None:
            continue
        groups[period]["value"] += float(value_fn(row) or 0)
        groups[period]["count"] += 1
    points = [
        {"period": period, **values}
        for period, values in sorted(groups.items())
    ]
    return {**_meta(db, bool(points)), "granularity": granularity, "points": points}


def _category(db, rows, key_fn, value_fn, limit=None):
    groups = defaultdict(lambda: {"value": 0.0, "count": 0})
    for row in rows:
        label = str(key_fn(row) or "Unknown")
        groups[label]["value"] += float(value_fn(row) or 0)
        groups[label]["count"] += 1
    points = [
        {"label": label, **values}
        for label, values in sorted(groups.items(), key=lambda item: item[1]["value"], reverse=True)
    ]
    if limit is not None:
        points = points[:limit]
    return {**_meta(db, bool(points)), "points": points}


def _sales(db):
    return [row for row in _docs(db, "sales", "sales") if row.get("status", "recorded") == "recorded"]


def _purchases(db):
    return _docs(db, "purchase", "purchasing")


def sales_revenue_trend(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    g = granularity if granularity in {"day", "week", "month"} else "month"
    return _series(db, _sales(db), "operation_date", lambda row: row.get("total_price"), g)


def sales_top_products(db: MongoAnalyticsSession, limit: int = 10) -> dict:
    products = {str(row.get("product_id")): row for row in _docs(db, "sales", "products")}
    return _category(
        db, _sales(db),
        lambda row: products.get(str(row.get("product_id")), {}).get("product_name") or row.get("product_id"),
        lambda row: row.get("total_price"), limit,
    )


def purchase_spend_trend(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    g = granularity if granularity in {"day", "week", "month"} else "month"
    return _series(db, _purchases(db), "created_at", lambda row: float(row.get("quantity") or 0) * float(row.get("unit_price") or 0), g)


def purchase_by_status_chart(db: MongoAnalyticsSession) -> dict:
    return _category(db, _purchases(db), lambda row: row.get("status"), lambda row: float(row.get("quantity") or 0) * float(row.get("unit_price") or 0))


def purchase_top_providers(db: MongoAnalyticsSession, limit: int = 10) -> dict:
    providers = {str(row.get("provider_id")): row for row in _docs(db, "purchase", "providers")}
    def label(row):
        provider = providers.get(str(row.get("provider_id")), {})
        return " ".join(filter(None, (provider.get("first_name"), provider.get("last_name")))) or provider.get("company_name") or row.get("provider_id")
    return _category(db, _purchases(db), label, lambda row: float(row.get("quantity") or 0) * float(row.get("unit_price") or 0), limit)


def purchase_top_raw_materials(db: MongoAnalyticsSession, limit: int = 10) -> dict:
    materials = {str(row.get("raw_material_id")): row for row in _docs(db, "purchase", "raw_materials")}
    return _category(
        db, _purchases(db),
        lambda row: materials.get(str(row.get("raw_material_id")), {}).get("raw_material_name") or row.get("raw_material_id"),
        lambda row: float(row.get("quantity") or 0) * float(row.get("unit_price") or 0), limit,
    )


def inventory_by_status_chart(db: MongoAnalyticsSession) -> dict:
    return _category(db, _docs(db, "inventory", "inventory"), lambda row: row.get("status"), lambda row: row.get("quantity"))


def inventory_stock_by_material(db: MongoAnalyticsSession, limit: int = 15) -> dict:
    materials = {str(row.get("raw_material_id")): row for row in _docs(db, "purchase", "raw_materials")}
    return _category(
        db, _docs(db, "inventory", "inventory"),
        lambda row: materials.get(str(row.get("raw_material_id")), {}).get("raw_material_name") or row.get("raw_material_id"),
        lambda row: row.get("quantity"), limit,
    )


def production_output_trend(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    g = granularity if granularity in {"day", "week", "month"} else "month"
    sources = {
        "intermediary": _docs(db, "production", "intermediary_products"),
        "final": _docs(db, "production", "final_products"),
    }
    series = []
    for name, rows in sources.items():
        report = _series(db, rows, "production_date", lambda row: row.get(f"{name}_product_quantity") or row.get("final_product_quantity") or row.get("intermediary_product_quantity"), g)
        series.append({"name": name, "points": [{"period": p["period"], "value": p["value"]} for p in report["points"]]})
    return {**_meta(db, any(item["points"] for item in series)), "granularity": g, "series": series}


def production_cost_trend(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    g = granularity if granularity in {"day", "week", "month"} else "month"
    rows = _docs(db, "production", "intermediary_products") + _docs(db, "production", "final_products")
    return _series(db, rows, "production_date", lambda row: row.get("total_cost"), g)


def _supply_rows(db):
    purchases = _purchases(db)
    materials = {str(row.get("raw_material_id")): row for row in _docs(db, "purchase", "raw_materials")}
    lots = _docs(db, "inventory", "inventory")
    intermediary = _docs(db, "production", "intermediary_products")
    final = _docs(db, "production", "final_products")
    rows = []
    for purchase in purchases:
        op = str(purchase.get("operation_id"))
        linked_lots = [lot for lot in lots if str(lot.get("source_purchase_operation_id")) == op]
        for lot in linked_lots or [None]:
            lot_id = str(lot.get("id")) if lot else None
            linked_intermediary = [r for r in intermediary if str(r.get("inventory_id")) == lot_id]
            linked_final = [r for r in final if str(r.get("inventory_id")) == lot_id]
            material = materials.get(str(purchase.get("raw_material_id")), {})
            rows.append({
                "purchase_operation_id": op,
                "inventory_id": lot_id,
                "raw_material_id": purchase.get("raw_material_id"),
                "raw_material_name": material.get("raw_material_name"),
                "purchase_quantity": purchase.get("quantity"),
                "purchase_unit_price": purchase.get("unit_price"),
                "purchase_status": purchase.get("status"),
                "inventory_quantity": lot.get("quantity") if lot else None,
                "inventory_status": lot.get("status") if lot else None,
                "intermediary_product_id": [r.get("intermediary_product_id") for r in linked_intermediary],
                "final_product_id": [r.get("final_product_id") for r in linked_final],
                "purchase_date": purchase.get("created_at"),
                "inventory_entry": lot.get("entry_date") if lot else None,
                "lot_expiry": lot.get("expiration_date") if lot else None,
            })
    return rows


def supply_chain_list(db: MongoAnalyticsSession, limit: int = 50) -> dict:
    rows = sorted(_supply_rows(db), key=lambda row: _dt(row.get("purchase_date")) or datetime.min.replace(tzinfo=timezone.utc), reverse=True)[:limit]
    items = [{
        "purchase_operation_id": row["purchase_operation_id"],
        "raw_material_name": row["raw_material_name"],
        "purchase_status": row["purchase_status"],
        "lot_count": int(row["inventory_id"] is not None),
        "intermediary_count": len(row["intermediary_product_id"]),
        "final_count": len(row["final_product_id"]),
        "purchase_date": row["purchase_date"],
    } for row in rows]
    return {**_meta(db, bool(items)), "items": items}


def supply_chain_trace(db: MongoAnalyticsSession, purchase_operation_id: str) -> dict:
    rows = [row for row in _supply_rows(db) if row["purchase_operation_id"] == purchase_operation_id]
    return {**_meta(db, bool(rows)), "purchase_operation_id": purchase_operation_id, "chain": rows}


def supply_chain_by_inventory(db: MongoAnalyticsSession, inventory_id: str) -> dict:
    rows = [row for row in _supply_rows(db) if row.get("inventory_id") == inventory_id]
    return {
        **_meta(db, bool(rows)),
        "inventory_id": inventory_id,
        "purchase_operation_id": rows[0]["purchase_operation_id"] if rows else None,
        "chain": rows,
    }


def margin_pnl_trend(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    g = granularity if granularity in {"day", "week", "month"} else "month"
    groups = defaultdict(lambda: {"sales_revenue": 0.0, "purchase_spend": 0.0, "production_cost": 0.0, "count": 0})
    sources = [
        (_sales(db), "operation_date", "sales_revenue", lambda r: r.get("total_price")),
        (_purchases(db), "created_at", "purchase_spend", lambda r: float(r.get("quantity") or 0) * float(r.get("unit_price") or 0)),
        (_docs(db, "production", "intermediary_products") + _docs(db, "production", "final_products"), "production_date", "production_cost", lambda r: r.get("total_cost")),
    ]
    for rows, date_key, field, value in sources:
        for row in rows:
            period = _period(row.get(date_key), g)
            if period:
                groups[period][field] += float(value(row) or 0)
                groups[period]["count"] += 1
    points = []
    for period, item in sorted(groups.items()):
        margin = item["sales_revenue"] - item["purchase_spend"] - item["production_cost"]
        points.append({"period": period, **item, "value": margin, "margin": margin, "margin_pct": round(margin / item["sales_revenue"] * 100, 2) if item["sales_revenue"] else None})
    return {**_meta(db, bool(points)), "granularity": g, "points": points}


def reorder_alerts(db: MongoAnalyticsSession, alert_level: str | None = None) -> dict:
    rows = _docs(db, "analytics", "reorder_alerts")
    if not rows:
        rows = [{
            "raw_material_id": row.get("raw_material_id"),
            "quantity_on_hand": row.get("quantity"),
            "alert_level": "no_consumption_data",
            "days_until_stockout": None,
        } for row in _docs(db, "inventory", "inventory")]
    valid = {"critical", "warning", "ok", "no_consumption_data"}
    if alert_level in valid:
        rows = [row for row in rows if row.get("alert_level") == alert_level]
    return {**_meta(db, bool(rows)), "alerts": rows, "critical_count": sum(r.get("alert_level") == "critical" for r in rows), "warning_count": sum(r.get("alert_level") == "warning" for r in rows)}


def cost_drift_report(db: MongoAnalyticsSession, threshold_pct: float = 10.0) -> dict:
    grouped = defaultdict(list)
    for row in _purchases(db):
        period = _period(row.get("created_at"), "month")
        if period and row.get("unit_price") is not None:
            grouped[(str(row.get("raw_material_id")), period)].append(float(row["unit_price"]))
    by_material = defaultdict(list)
    for (material_id, period), prices in grouped.items():
        by_material[material_id].append((period, sum(prices) / len(prices), len(prices)))
    names = {str(row.get("raw_material_id")): row.get("raw_material_name") for row in _docs(db, "purchase", "raw_materials")}
    drifted = []
    for material_id, values in by_material.items():
        values.sort()
        if len(values) < 2:
            continue
        previous, current = values[-2], values[-1]
        if previous[1] and (current[1] - previous[1]) / previous[1] * 100 > threshold_pct:
            drifted.append({"raw_material_id": material_id, "raw_material_name": names.get(material_id), "current_month": current[0], "prev_month": previous[0], "current_avg_price": current[1], "prev_avg_price": previous[1], "pct_change": round((current[1] - previous[1]) / previous[1] * 100, 2), "order_count": current[2]})
    drifted.sort(key=lambda row: row["pct_change"], reverse=True)
    return {**_meta(db, bool(drifted)), "threshold_pct": threshold_pct, "drifted": drifted}


def dashboard_business_trend(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    g = granularity if granularity in {"day", "week", "month"} else "month"
    sales = defaultdict(lambda: {"sales_revenue": 0.0, "sale_count": 0, "purchase_spend": 0.0, "purchase_count": 0})
    for row in _sales(db):
        period = _period(row.get("operation_date"), g)
        if period:
            sales[period]["sales_revenue"] += float(row.get("total_price") or 0)
            sales[period]["sale_count"] += 1
    for row in _purchases(db):
        period = _period(row.get("created_at"), g)
        if period:
            sales[period]["purchase_spend"] += float(row.get("quantity") or 0) * float(row.get("unit_price") or 0)
            sales[period]["purchase_count"] += 1
    points = [{"period": period, **values} for period, values in sorted(sales.items())]
    return {**_meta(db, bool(points)), "granularity": g, "points": points}


def _growth(points):
    result = []
    previous = None
    for point in points:
        value = float(point["value"])
        result.append({**point, "growth_pct": round((value - previous) / previous * 100, 2) if previous else None})
        previous = value
    return result


def sales_growth(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    report = sales_revenue_trend(db, granularity)
    report["points"] = _growth(report["points"])
    return report


def purchase_growth(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    report = purchase_spend_trend(db, granularity)
    report["points"] = _growth(report["points"])
    return report


def sales_aov_trend(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    groups = defaultdict(list)
    for row in _sales(db):
        period = _period(row.get("operation_date"), granularity)
        if period:
            groups[period].append(row)
    points = [{"period": period, "value": sum(float(r.get("total_price") or 0) for r in rows) / len(rows), "count": len(rows)} for period, rows in sorted(groups.items())]
    return {**_meta(db, bool(points)), "granularity": granularity, "points": points}


def sales_product_concentration(db: MongoAnalyticsSession) -> dict:
    return _category(db, _sales(db), lambda row: row.get("product_id"), lambda row: row.get("total_price"))


def purchase_provider_concentration(db: MongoAnalyticsSession) -> dict:
    return _category(db, _purchases(db), lambda row: row.get("provider_id"), lambda row: float(row.get("quantity") or 0) * float(row.get("unit_price") or 0))


def inventory_coverage(db: MongoAnalyticsSession) -> dict:
    now = datetime.now(timezone.utc)
    eligible = [
        row
        for row in _docs(db, "inventory", "inventory")
        if row.get("status") in {"released", "in_use", "quarantine"}
    ]
    lot_to_material = {
        str(row.get("inventory_id", row.get("id"))): str(row.get("raw_material_id"))
        for row in eligible
    }
    on_hand = defaultdict(float)
    for row in eligible:
        material_id = str(row.get("raw_material_id"))
        on_hand[material_id] += float(row.get("quantity") or 0)

    consumed = defaultdict(float)
    cutoff = now - timedelta(days=30)
    for row in _docs(db, "inventory", "inventory_history"):
        occurred_at = _dt(row.get("occurred_at"))
        if occurred_at and cutoff <= occurred_at <= now:
            material_id = lot_to_material.get(str(row.get("inventory_id")))
            if material_id:
                consumed[material_id] += float(row.get("exit_quantity") or 0)

    coverage = [
        quantity / (consumed[material_id] / 30)
        for material_id, quantity in on_hand.items()
        if quantity > 0 and consumed[material_id] > 0
    ]
    total_on_hand = sum(on_hand.values())
    daily_consumption = sum(consumed.values()) / 30
    avg_cover = total_on_hand / daily_consumption if daily_consumption else None
    return {
        **_meta(db, bool(eligible)),
        "median_days_cover": median(coverage) if coverage else None,
        "avg_days_cover": avg_cover,
        "implied_annual_turns": (daily_consumption * 365 / total_on_hand) if total_on_hand else None,
        "materials_tracked": len(on_hand),
        "total_on_hand": total_on_hand,
    }


def inventory_fill_rate(db: MongoAnalyticsSession) -> dict:
    rows = _docs(db, "inventory", "inventory_notifications")
    completed = [row for row in rows if row.get("status") in {"approved", "rejected"} or row.get("quantity_accepted") is not None]
    claimed = sum(float(row.get("quantity_claimed") or 0) for row in completed)
    accepted = sum(float(row.get("quantity_accepted") or 0) for row in completed)
    rate = accepted / claimed if claimed else None
    return {**_meta(db, bool(completed)), "fill_rate": round(rate, 4) if rate is not None else None, "fill_rate_pct": round(rate * 100, 2) if rate is not None else None, "claimed_qty": claimed, "accepted_qty": accepted, "notification_count": len(completed)}


def inventory_expiry_risk(db: MongoAnalyticsSession) -> dict:
    now = datetime.now(timezone.utc)
    eligible = [row for row in _docs(db, "inventory", "inventory") if row.get("status") in {"released", "in_use", "quarantine"}]
    within = {days: [row for row in eligible if (expiry := _dt(row.get("expiration_date"))) and now <= expiry <= now + timedelta(days=days)] for days in (7, 30)}
    return {**_meta(db, bool(eligible)), "qty_7d": sum(float(r.get("quantity") or 0) for r in within[7]), "qty_30d": sum(float(r.get("quantity") or 0) for r in within[30]), "lots_7d": len(within[7]), "lots_30d": len(within[30])}


def production_efficiency(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    g = granularity if granularity in {"day", "week", "month"} else "month"
    intermediary = _docs(db, "production", "intermediary_products")
    final = _docs(db, "production", "final_products")
    output = [
        (row, row.get("intermediary_product_quantity"))
        for row in intermediary
    ] + [
        (row, row.get("final_product_quantity"))
        for row in final
    ]
    waste_cost = sum(float(row.get("price") or 0) for row in _docs(db, "production", "waste"))
    production_cost = sum(
        float(row.get("total_cost") or 0)
        for row in intermediary + final
    )
    output_qty = sum(float(quantity or 0) for _, quantity in output)
    input_qty = sum(float(row.get("inventory_quantity") or 0) for row in intermediary + final)

    periods = defaultdict(lambda: {"output_qty": 0.0, "input_qty": 0.0, "production_cost": 0.0})
    for row, quantity in output:
        period = _period(row.get("production_date"), g)
        if period is None:
            continue
        periods[period]["output_qty"] += float(quantity or 0)
        periods[period]["input_qty"] += float(row.get("inventory_quantity") or 0)
        periods[period]["production_cost"] += float(row.get("total_cost") or 0)
    points = []
    for period, values in sorted(periods.items()):
        yield_pct = values["output_qty"] / values["input_qty"] * 100 if values["input_qty"] else None
        points.append({
            "period": period,
            **values,
            "yield_pct": round(yield_pct, 2) if yield_pct is not None else None,
            "value": round(yield_pct, 2) if yield_pct is not None else 0.0,
            "count": 1,
        })

    has_data = bool(production_cost or output_qty or waste_cost)
    waste_ratio = waste_cost / production_cost if production_cost else None
    yield_pct = output_qty / input_qty * 100 if input_qty else None
    return {
        **_meta(db, has_data),
        "granularity": g,
        "kpis": {
            "waste_cost": waste_cost,
            "production_cost": production_cost,
            "waste_cost_ratio": round(waste_ratio, 4) if waste_ratio is not None else None,
            "waste_cost_ratio_pct": round(waste_ratio * 100, 2) if waste_ratio is not None else None,
            "output_qty": output_qty,
            "input_qty": input_qty,
            "yield_pct": round(yield_pct, 2) if yield_pct is not None else None,
        },
        "points": points,
    }


def business_correlation(db: MongoAnalyticsSession, granularity: str = "month") -> dict:
    report = dashboard_business_trend(db, granularity)
    return {**report, "correlation": None, "message": report.get("message") or "Correlation is unavailable until multiple time buckets exist."}
