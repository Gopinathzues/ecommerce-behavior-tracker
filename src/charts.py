from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt

from analytics import summarize_by_category, summarize_by_month, summarize_segments
from cleaner import load_and_clean_orders
from features import build_customer_features


def plot_monthly_revenue(
    monthly_rows: list[dict[str, Any]],
    output_path: Path,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    months = [row["order_month"] for row in monthly_rows]
    revenues = [float(row["realized_revenue"]) for row in monthly_rows]

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    ax.plot(months, revenues, marker="o", linewidth=2.2, color="#1f77b4")
    ax.set_title("Monthly Realized Revenue Trend", fontsize=13, fontweight="bold")
    ax.set_xlabel("Order Month")
    ax.set_ylabel("Realized Revenue")
    ax.grid(True, linestyle="--", alpha=0.4)
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)
    return output_path


def plot_category_revenue(
    category_rows: list[dict[str, Any]],
    output_path: Path,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    categories = [row["product_category"] for row in category_rows]
    revenues = [float(row["realized_revenue"]) for row in category_rows]

    fig, ax = plt.subplots(figsize=(8.5, 4.8), dpi=150)
    bars = ax.barh(categories[::-1], revenues[::-1], color="#2ca02c")
    ax.set_title("Realized Revenue by Product Category", fontsize=13, fontweight="bold")
    ax.set_xlabel("Realized Revenue")
    ax.set_ylabel("Product Category")
    ax.grid(True, axis="x", linestyle="--", alpha=0.4)
    for bar in bars:
        width = bar.get_width()
        ax.text(
            width,
            bar.get_y() + bar.get_height() / 2,
            f" {width:,.0f}",
            va="center",
            fontsize=9,
        )
    plt.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)
    return output_path


def plot_segment_revenue(
    segment_rows: list[dict[str, Any]],
    output_path: Path,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    segments = [row["customer_segment"] for row in segment_rows]
    revenues = [float(row["total_realized_revenue"]) for row in segment_rows]

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    bars = ax.bar(segments, revenues, color="#ff7f0e")
    ax.set_title("Realized Revenue by Customer Segment", fontsize=13, fontweight="bold")
    ax.set_xlabel("Customer Segment")
    ax.set_ylabel("Total Realized Revenue")
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)
    plt.xticks(rotation=25, ha="right")
    for bar in bars:
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            height,
            f"{height:,.0f}",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    plt.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)
    return output_path


def generate_all_charts(
    orders: list[dict[str, Any]],
    customer_features: list[dict[str, Any]],
    charts_dir: Path,
) -> list[Path]:
    monthly_path = plot_monthly_revenue(
        summarize_by_month(orders),
        charts_dir / "monthly_revenue.png",
    )
    category_path = plot_category_revenue(
        summarize_by_category(orders),
        charts_dir / "category_revenue.png",
    )
    segment_path = plot_segment_revenue(
        summarize_segments(customer_features),
        charts_dir / "segment_revenue.png",
    )
    return [monthly_path, category_path, segment_path]


if __name__ == "__main__":
    cleaned_orders, _ = load_and_clean_orders(Path("data/raw/orders.csv"))
    cust_features = build_customer_features(cleaned_orders)
    created = generate_all_charts(
        cleaned_orders,
        cust_features,
        Path("outputs/charts"),
    )
    print("Generated charts:")
    for path in created:
        print(" -", path)
        