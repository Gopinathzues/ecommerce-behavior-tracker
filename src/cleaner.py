from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any

VALID_STATUSES = {'Completed', 'Cancelled', 'Returned'}


def clean_orders(raw_rows: list[dict[str, str]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    cleaned: list[dict[str, Any]] = []
    seen_order_ids: set[str] = set()
    stats = {
        'input_rows': len(raw_rows),
        'dropped_duplicates': 0,
        'dropped_invalid': 0,
        'output_rows': 0,
    }

    for row in raw_rows:
        order_id = (row.get('order_id') or '').strip()
        customer_id = (row.get('customer_id') or '').strip()
        category = (row.get('product_category') or '').strip().title()
        status = (row.get('order_status') or '').strip().title()
        region = (row.get('region') or '').strip().title()
        date_str = (row.get('order_date') or '').strip()

        if not order_id or not customer_id:
            stats['dropped_invalid'] += 1
            continue

        if order_id in seen_order_ids:
            stats['dropped_duplicates'] += 1
            continue

        try:
            order_dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
            quantity = int(row['quantity'])
            unit_price = float(row['unit_price'])
            discount_pct = float(row['discount_pct'])
        except (KeyError, ValueError, TypeError):
            stats['dropped_invalid'] += 1
            continue

        if quantity <= 0 or unit_price <= 0.0 or not (0.0 <= discount_pct <= 100.0):
            stats['dropped_invalid'] += 1
            continue

        if status not in VALID_STATUSES:
            stats['dropped_invalid'] += 1
            continue

        seen_order_ids.add(order_id)

        gross_amount = round(quantity * unit_price, 2)
        discount_amount = round(gross_amount * (discount_pct / 100.0), 2)
        net_amount = round(gross_amount - discount_amount, 2)
        realized_revenue = net_amount if status == 'Completed' else 0.0

        cleaned.append(
            {
                'order_id': order_id,
                'customer_id': customer_id,
                'order_date': order_dt,
                'order_month': order_dt.strftime('%Y-%m'),
                'product_category': category,
                'quantity': quantity,
                'unit_price': round(unit_price, 2),
                'discount_pct': round(discount_pct, 2),
                'gross_amount': gross_amount,
                'discount_amount': discount_amount,
                'net_amount': net_amount,
                'realized_revenue': realized_revenue,
                'order_status': status,
                'is_completed': status == 'Completed',
                'region': region,
            }
        )

    stats['output_rows'] = len(cleaned)
    return cleaned, stats


def load_and_clean_orders(
    input_csv: Path,
    output_csv: Path | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    with input_csv.open('r', newline='', encoding='utf-8') as f:
        raw_rows = list(csv.DictReader(f))

    cleaned, stats = clean_orders(raw_rows)

    if output_csv is not None:
        output_csv.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = [
            'order_id',
            'customer_id',
            'order_date',
            'order_month',
            'product_category',
            'quantity',
            'unit_price',
            'discount_pct',
            'gross_amount',
            'discount_amount',
            'net_amount',
            'realized_revenue',
            'order_status',
            'is_completed',
            'region',
        ]
        with output_csv.open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in cleaned:
                out = dict(r)
                out['order_date'] = r['order_date'].strftime('%Y-%m-%d %H:%M:%S')
                writer.writerow(out)

    return cleaned, stats


if __name__ == '__main__':
    rows, summary = load_and_clean_orders(
        Path('data/raw/orders.csv'),
        Path('data/processed/orders_cleaned.csv'),
    )
    print('Cleaning stats:', summary)
    print('Sample cleaned row:', rows[0])
