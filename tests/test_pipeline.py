from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from analytics import (
    compute_kpis,
    summarize_by_category,
    summarize_by_month,
    summarize_segments,
)
from charts import generate_all_charts
from cleaner import clean_orders
from data_loader import generate_raw_orders, validate_orders_csv
from features import build_customer_features


def test_generate_and_validate_raw_orders(tmp_path: Path) -> None:
    csv_path = tmp_path / "orders.csv"
    generate_raw_orders(csv_path, num_rows=50, num_customers=10, seed=123)
    report = validate_orders_csv(csv_path)
    assert report.is_valid is True
    assert report.row_count == 50
    assert report.missing_columns == []
    assert report.errors == []


def test_clean_orders_filters_bad_rows_and_computes_revenue() -> None:
    raw_rows = [
        {
            "order_id": "ORD-1",
            "customer_id": "C-1",
            "order_date": "2026-03-10 10:00:00",
            "product_category": "electronics",
            "quantity": "2",
            "unit_price": "500.00",
            "discount_pct": "10",
            "order_status": "completed",
            "region": "south",
        },
        {
            "order_id": "ORD-1",
            "customer_id": "C-1",
            "order_date": "2026-03-10 10:00:00",
            "product_category": "Electronics",
            "quantity": "2",
            "unit_price": "500.00",
            "discount_pct": "10",
            "order_status": "Completed",
            "region": "South",
        },
        {
            "order_id": "ORD-2",
            "customer_id": "C-2",
            "order_date": "2026-03-11 12:00:00",
            "product_category": "Books",
            "quantity": "1",
            "unit_price": "300.00",
            "discount_pct": "0",
            "order_status": "Cancelled",
            "region": "North",
        },
        {
            "order_id": "ORD-3",
            "customer_id": "C-3",
            "order_date": "invalid-date",
            "product_category": "Books",
            "quantity": "-1",
            "unit_price": "100.00",
            "discount_pct": "5",
            "order_status": "Completed",
            "region": "East",
        },
    ]

    cleaned, stats = clean_orders(raw_rows)
    assert stats["input_rows"] == 4
    assert stats["dropped_duplicates"] == 1
    assert stats["dropped_invalid"] == 1
    assert stats["output_rows"] == 2
    assert cleaned[0]["realized_revenue"] == 900.0
    assert cleaned[1]["realized_revenue"] == 0.0


def test_customer_features_kpis_and_charts(tmp_path: Path) -> None:
    orders = [
        {
            "order_id": "ORD-10",
            "customer_id": "CUST-1",
            "order_date": datetime(2026, 2, 1, 10, 0, 0),
            "order_month": "2026-02",
            "product_category": "Electronics",
            "quantity": 1,
            "unit_price": 1000.0,
            "discount_pct": 0.0,
            "gross_amount": 1000.0,
            "discount_amount": 0.0,
            "net_amount": 1000.0,
            "realized_revenue": 1000.0,
            "order_status": "Completed",
            "is_completed": True,
            "region": "South",
        },
        {
            "order_id": "ORD-11",
            "customer_id": "CUST-1",
            "order_date": datetime(2026, 3, 15, 14, 0, 0),
            "order_month": "2026-03",
            "product_category": "Electronics",
            "quantity": 2,
            "unit_price": 500.0,
            "discount_pct": 10.0,
            "gross_amount": 1000.0,
            "discount_amount": 100.0,
            "net_amount": 900.0,
            "realized_revenue": 900.0,
            "order_status": "Completed",
            "is_completed": True,
            "region": "South",
        },
        {
            "order_id": "ORD-12",
            "customer_id": "CUST-2",
            "order_date": datetime(2026, 3, 20, 16, 0, 0),
            "order_month": "2026-03",
            "product_category": "Home",
            "quantity": 1,
            "unit_price": 400.0,
            "discount_pct": 0.0,
            "gross_amount": 400.0,
            "discount_amount": 0.0,
            "net_amount": 400.0,
            "realized_revenue": 400.0,
            "order_status": "Completed",
            "is_completed": True,
            "region": "West",
        },
    ]

    features = build_customer_features(orders, snapshot_date=datetime(2026, 3, 25, 0, 0, 0))
    assert len(features) == 2

    kpis = compute_kpis(orders, features)
    assert kpis["total_orders"] == 3
    assert kpis["total_realized_revenue"] == 2300.0
    assert kpis["repeat_customers"] == 1

    assert len(summarize_by_category(orders)) == 2
    assert len(summarize_by_month(orders)) == 2
    assert len(summarize_segments(features)) >= 1

    charts_dir = tmp_path / "charts"
    generated = generate_all_charts(orders, features, charts_dir)
    assert len(generated) == 3
    for chart_file in generated:
        assert chart_file.exists() and chart_file.stat().st_size > 0