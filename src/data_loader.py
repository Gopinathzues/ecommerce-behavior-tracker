from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable

REQUIRED_COLUMNS = [
    "order_id",
    "customer_id",
    "order_date",
    "product_category",
    "quantity",
    "unit_price",
    "discount_pct",
    "order_status",
    "region",
]

CATEGORIES = ["Electronics", "Apparel", "Home", "Beauty", "Books"]
STATUSES = ["Completed", "Cancelled", "Returned"]
REGIONS = ["North", "South", "East", "West"]


@dataclass(frozen=True)
class ValidationReport:
    is_valid: bool
    row_count: int
    missing_columns: list[str]
    errors: list[str]


def generate_raw_orders(
    output_csv: Path,
    num_rows: int = 500,
    num_customers: int = 120,
    seed: int = 42,
) -> Path:
    rng = random.Random(seed)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    start_date = datetime(2026, 1, 1, 9, 0, 0)

    category_prices = {
        "Electronics": (400.0, 2500.0),
        "Apparel": (150.0, 1200.0),
        "Home": (200.0, 1800.0),
        "Beauty": (100.0, 900.0),
        "Books": (120.0, 700.0),
    }

    with output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=REQUIRED_COLUMNS)
        writer.writeheader()

        for i in range(1, num_rows + 1):
            category = rng.choice(CATEGORIES)
            low, high = category_prices[category]
            day_offset = rng.randint(0, 179)
            hour_offset = rng.randint(0, 13)
            order_dt = start_date + timedelta(days=day_offset, hours=hour_offset)

            writer.writerow(
                {
                    "order_id": f"ORD-{i:05d}",
                    "customer_id": f"CUST-{rng.randint(1, num_customers):04d}",
                    "order_date": order_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "product_category": category,
                    "quantity": rng.randint(1, 5),
                    "unit_price": round(rng.uniform(low, high), 2),
                    "discount_pct": rng.choice([0, 5, 10, 15, 20, 25]),
                    "order_status": rng.choices(STATUSES, weights=[0.80, 0.12, 0.08], k=1)[0],
                    "region": rng.choice(REGIONS),
                }
            )

    return output_csv


def validate_orders_csv(csv_path: Path) -> ValidationReport:
    errors: list[str] = []
    if not csv_path.exists():
        return ValidationReport(False, 0, REQUIRED_COLUMNS.copy(), [f"File not found: {csv_path}"])

    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        missing_cols = [col for col in REQUIRED_COLUMNS if col not in fieldnames]
        if missing_cols:
            return ValidationReport(False, 0, missing_cols, [f"Missing columns: {missing_cols}"])

        row_count = 0
        for idx, row in enumerate(reader, start=2):
            row_count += 1
            if not row.get("order_id") or not row.get("customer_id"):
                errors.append(f"Row {idx}: missing order_id or customer_id")
            try:
                qty = int(row["quantity"])
                if qty <= 0:
                    errors.append(f"Row {idx}: quantity must be > 0, got {qty}")
            except (ValueError, TypeError):
                errors.append(f"Row {idx}: invalid quantity '{row.get('quantity')}'")

            try:
                price = float(row["unit_price"])
                if price <= 0:
                    errors.append(f"Row {idx}: unit_price must be > 0, got {price}")
            except (ValueError, TypeError):
                errors.append(f"Row {idx}: invalid unit_price '{row.get('unit_price')}'")

            try:
                disc = float(row["discount_pct"])
                if not (0.0 <= disc <= 100.0):
                    errors.append(f"Row {idx}: discount_pct out of range [0, 100]: {disc}")
            except (ValueError, TypeError):
                errors.append(f"Row {idx}: invalid discount_pct '{row.get('discount_pct')}'")

            if row.get("product_category") not in CATEGORIES:
                errors.append(f"Row {idx}: unexpected category '{row.get('product_category')}'")
            if row.get("order_status") not in STATUSES:
                errors.append(f"Row {idx}: unexpected status '{row.get('order_status')}'")
            if row.get("region") not in REGIONS:
                errors.append(f"Row {idx}: unexpected region '{row.get('region')}'")

            try:
                datetime.strptime(row["order_date"], "%Y-%m-%d %H:%M:%S")
            except (ValueError, TypeError):
                errors.append(f"Row {idx}: invalid order_date '{row.get('order_date')}'")

    return ValidationReport(
        is_valid=(row_count > 0 and len(errors) == 0),
        row_count=row_count,
        missing_columns=[],
        errors=errors[:10],
    )


if __name__ == "__main__":
    raw_path = Path("data/raw/orders.csv")
    generate_raw_orders(raw_path)
    report = validate_orders_csv(raw_path)
    print(report)
