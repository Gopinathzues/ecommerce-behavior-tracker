from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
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
from cleaner import load_and_clean_orders
from data_loader import generate_raw_orders, validate_orders_csv
from features import build_customer_features


def render_markdown_table(rows: list[dict[str, object]]) -> None:
    if not rows:
        st.info("No records available for the selected filters.")
        return
    headers = list(rows[0].keys())
    header_line = "| " + " | ".join(str(h).replace("|", "\\|") for h in headers) + " |"
    divider_line = "| " + " | ".join("---" for _ in headers) + " |"
    body_lines = [
        "| " + " | ".join(str(row.get(h, "")).replace("|", "\\|") for h in headers) + " |"
        for row in rows
    ]
    st.markdown("\n".join([header_line, divider_line, *body_lines]))


st.set_page_config(
    page_title="E-Commerce Customer & Order Behavior Tracker",
    page_icon="📊",
    layout="wide",
)

st.title("E-Commerce Customer & Order Behavior Tracker")
st.caption("Order revenue tracking, RFM customer segmentation, and category/monthly behavior analytics.")

raw_csv_path = PROJECT_ROOT / "data" / "raw" / "orders.csv"
charts_dir = PROJECT_ROOT / "outputs" / "charts"

if not raw_csv_path.exists():
    generate_raw_orders(raw_csv_path)

report = validate_orders_csv(raw_csv_path)
if not report.is_valid:
    st.error(f"Raw dataset validation failed: {report.errors}")
    st.stop()

all_orders, clean_stats = load_and_clean_orders(raw_csv_path)
all_features = build_customer_features(all_orders)

# Sidebar filters
st.sidebar.header("Filters")
categories = sorted({str(r["product_category"]) for r in all_orders})
regions = sorted({str(r["region"]) for r in all_orders})
statuses = sorted({str(r["order_status"]) for r in all_orders})

selected_categories = st.sidebar.multiselect("Product Category", categories, default=categories)
selected_regions = st.sidebar.multiselect("Region", regions, default=regions)
selected_statuses = st.sidebar.multiselect("Order Status", statuses, default=statuses)

filtered_orders = [
    r
    for r in all_orders
    if r["product_category"] in selected_categories
    and r["region"] in selected_regions
    and r["order_status"] in selected_statuses
]

filtered_features = build_customer_features(filtered_orders)
kpis = compute_kpis(filtered_orders, filtered_features)

# Top KPI row
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Realized Revenue", f"{kpis['total_realized_revenue']:,.2f}")
col2.metric("Total Orders", f"{kpis['total_orders']:,}")
col3.metric("Completion Rate", f"{kpis['completion_rate_pct']:.1f}%")
col4.metric("Avg Order Value", f"{kpis['avg_order_value']:,.2f}")
col5.metric("Repeat Customer Rate", f"{kpis['repeat_rate_pct']:.1f}%")

st.divider()

# Regenerate charts from current filtered view and render
if filtered_orders and filtered_features:
    generate_all_charts(filtered_orders, filtered_features, charts_dir)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Monthly Realized Revenue")
        st.image(str(charts_dir / "monthly_revenue.png"), use_container_width=True)
    with c2:
        st.subheader("Revenue by Product Category")
        st.image(str(charts_dir / "category_revenue.png"), use_container_width=True)

    st.subheader("Revenue by Customer Segment (RFM)")
    st.image(str(charts_dir / "segment_revenue.png"), use_container_width=True)

    st.divider()

    t1, t2 = st.columns(2)
    with t1:
        st.subheader("Category Breakdown")
        render_markdown_table(summarize_by_category(filtered_orders))
    with t2:
        st.subheader("Customer Segment Summary")
        render_markdown_table(summarize_segments(filtered_features))

    with st.expander("Monthly Summary & Data Cleaning Audit"):
        st.write("Cleaning Summary:", clean_stats)
        render_markdown_table(summarize_by_month(filtered_orders))
else:
    st.warning("No orders match the current filter selection. Adjust filters in the sidebar.")