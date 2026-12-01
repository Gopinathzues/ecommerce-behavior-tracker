from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np


def build_customer_features(
    orders: list[dict[str, Any]],
    snapshot_date: datetime | None = None,
) -> list[dict[str, Any]]:
    if not orders:
        return []

    max_order_dt = max(row['order_date'] for row in orders)
    ref_dt = snapshot_date or max_order_dt

    by_customer: dict[str, list[dict[str, Any]]] = {}
    for row in orders:
        by_customer.setdefault(row['customer_id'], []).append(row)

    customer_rows: list[dict[str, Any]] = []
    monetary_values: list[float] = []

    for cust_id, cust_orders in sorted(by_customer.items()):
        order_count = len(cust_orders)
        completed_orders = [o for o in cust_orders if o.get('is_completed')]
        completed_count = len(completed_orders)

        last_order_dt = max(o['order_date'] for o in cust_orders)
        first_order_dt = min(o['order_date'] for o in cust_orders)
        recency_days = max(0, (ref_dt - last_order_dt).days)
        tenure_days = max(0, (last_order_dt - first_order_dt).days)

        realized_spend = round(sum(float(o.get('realized_revenue', 0.0)) for o in cust_orders), 2)
        total_items = sum(int(o.get('quantity', 0)) for o in completed_orders)
        avg_order_value = round(realized_spend / completed_count, 2) if completed_count > 0 else 0.0
        avg_discount_pct = round(
            float(np.mean([float(o.get('discount_pct', 0.0)) for o in cust_orders])),
            2,
        )

        favorite_category = 'None'
        if cust_orders:
            cat_counts: dict[str, int] = {}
            for o in cust_orders:
                cat = str(o.get('product_category', 'Unknown'))
                cat_counts[cat] = cat_counts.get(cat, 0) + 1
            favorite_category = max(cat_counts.items(), key=lambda kv: (kv[1], kv[0]))[0]

        monetary_values.append(realized_spend)
        customer_rows.append(
            {
                'customer_id': cust_id,
                'recency_days': recency_days,
                'tenure_days': tenure_days,
                'order_count': order_count,
                'completed_count': completed_count,
                'is_repeat_customer': order_count >= 2,
                'monetary_realized': realized_spend,
                'avg_order_value': avg_order_value,
                'total_completed_items': total_items,
                'avg_discount_pct': avg_discount_pct,
                'favorite_category': favorite_category,
                'last_order_date': last_order_dt.strftime('%Y-%m-%d'),
            }
        )

    high_value_threshold = float(np.percentile(np.array(monetary_values, dtype=float), 75)) if monetary_values else 0.0

    for row in customer_rows:
        rec = row['recency_days']
        freq = row['completed_count']
        mon = row['monetary_realized']

        if freq >= 3 and rec <= 45 and mon >= high_value_threshold:
            segment = 'VIP'
        elif freq >= 2 and rec <= 60:
            segment = 'Loyal'
        elif rec > 75 and mon >= high_value_threshold:
            segment = 'At Risk High-Value'
        elif rec > 75:
            segment = 'At Risk'
        elif freq == 1:
            segment = 'One-Time / New'
        else:
            segment = 'Promising'

        row['customer_segment'] = segment

    return customer_rows


def save_customer_features(features: list[dict[str, Any]], output_csv: Path) -> Path:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    if not features:
        return output_csv
    fieldnames = list(features[0].keys())
    with output_csv.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(features)
    return output_csv


if __name__ == '__main__':
    from cleaner import load_and_clean_orders

    cleaned_orders, _ = load_and_clean_orders(Path('data/raw/orders.csv'))
    cust_features = build_customer_features(cleaned_orders)
    out_file = save_customer_features(cust_features, Path('data/processed/customer_features.csv'))
    print('Customers modeled:', len(cust_features))
    print('Repeat customers:', sum(1 for c in cust_features if c['is_repeat_customer']))
    print('Saved to:', out_file)
    print('Sample customer:', cust_features[0])
