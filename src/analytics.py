from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np


def compute_kpis(
    orders: list[dict[str, Any]],
    customer_features: list[dict[str, Any]],
) -> dict[str, Any]:
    total_orders = len(orders)
    completed_orders = [o for o in orders if o.get("is_completed")]
    completed_count = len(completed_orders)

    total_realized_revenue = round(
        sum(float(o.get("realized_revenue", 0.0)) for o in orders),
        2,
    )
    total_gross_amount = round(
        sum(float(o.get("gross_amount", 0.0)) for o in orders),
        2,
    )
    total_discount_given = round(
        sum(float(o.get("discount_amount", 0.0)) for o in orders),
        2,
    )
    avg_order_value = (
        round(total_realized_revenue / completed_count, 2)
        if completed_count > 0
        else 0.0
    )
    completion_rate_pct = (
        round((completed_count / total_orders) * 100.0, 2)
        if total_orders > 0
        else 0.0
    )

    total_customers = len(customer_features)
    repeat_customers = sum(
        1 for c in customer_features if bool(c.get("is_repeat_customer"))
    )
    repeat_rate_pct = (
        round((repeat_customers / total_customers) * 100.0, 2)
        if total_customers > 0
        else 0.0
    )

    monetary_arr = np.array(
        [float(c.get("monetary_realized", 0.0)) for c in customer_features],
        dtype=float,
    )
    median_customer_spend = (
        round(float(np.median(monetary_arr)), 2)
        if monetary_arr.size > 0
        else 0.0
    )

    return {
        "total_orders": total_orders,
        "completed_orders": completed_count,
        "completion_rate_pct": completion_rate_pct,
        "total_gross_amount": total_gross_amount,
        "total_discount_given": total_discount_given,
        "total_realized_revenue": total_realized_revenue,
        "avg_order_value": avg_order_value,
        "total_customers": total_customers,
        "repeat_customers": repeat_customers,
        "repeat_rate_pct": repeat_rate_pct,
        "median_customer_spend": median_customer_spend,
    }


def summarize_by_category(orders: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in orders:
        cat = str(row.get("product_category", "Unknown"))
        grouped.setdefault(cat, []).append(row)

    summary: list[dict[str, Any]] = []
    for cat, rows in sorted(grouped.items()):
        order_count = len(rows)
        realized_rev = round(
            sum(float(r.get("realized_revenue", 0.0)) for r in rows),
            2,
        )
        units_sold = sum(
            int(r.get("quantity", 0)) for r in rows if r.get("is_completed")
        )
        avg_disc = round(
            float(np.mean([float(r.get("discount_pct", 0.0)) for r in rows])),
            2,
        )
        summary.append(
            {
                "product_category": cat,
                "order_count": order_count,
                "units_sold": units_sold,
                "realized_revenue": realized_rev,
                "avg_discount_pct": avg_disc,
            }
        )

    summary.sort(key=lambda item: item["realized_revenue"], reverse=True)
    return summary


def summarize_by_month(orders: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in orders:
        month = str(row.get("order_month", "Unknown"))
        grouped.setdefault(month, []).append(row)

    summary: list[dict[str, Any]] = []
    for month, rows in sorted(grouped.items()):
        realized_rev = round(
            sum(float(r.get("realized_revenue", 0.0)) for r in rows),
            2,
        )
        completed_cnt = sum(1 for r in rows if r.get("is_completed"))
        summary.append(
            {
                "order_month": month,
                "total_orders": len(rows),
                "completed_orders": completed_cnt,
                "realized_revenue": realized_rev,
            }
        )
    return summary


def summarize_segments(
    customer_features: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in customer_features:
        seg = str(row.get("customer_segment", "Unknown"))
        grouped.setdefault(seg, []).append(row)

    summary: list[dict[str, Any]] = []
    for seg, rows in sorted(grouped.items()):
        cust_cnt = len(rows)
        total_rev = round(
            sum(float(r.get("monetary_realized", 0.0)) for r in rows),
            2,
        )
        avg_recency = round(
            float(np.mean([float(r.get("recency_days", 0.0)) for r in rows])),
            1,
        )
        summary.append(
            {
                "customer_segment": seg,
                "customer_count": cust_cnt,
                "total_realized_revenue": total_rev,
                "avg_recency_days": avg_recency,
            }
        )

    summary.sort(key=lambda item: item["total_realized_revenue"], reverse=True)
    return summary


if __name__ == "__main__":
    from cleaner import load_and_clean_orders
    from features import build_customer_features

    cleaned_orders, _ = load_and_clean_orders(Path("data/raw/orders.csv"))
    cust_feats = build_customer_features(cleaned_orders)

    kpis = compute_kpis(cleaned_orders, cust_feats)
    print("=== KPIs ===")
    for k, v in kpis.items():
        print(f"{k}: {v}")

    print("\n=== Top Categories ===")
    for row in summarize_by_category(cleaned_orders):
        print(row)

    print("\n=== Customer Segments ===")
    for row in summarize_segments(cust_feats):
        print(row)