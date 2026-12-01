from __future__ import annotations

import csv
import io
import sys
import tempfile
from pathlib import Path
from typing import Any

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


def rows_to_csv_bytes(
    rows: list[dict[str, Any]],
    columns: list[str] | None = None,
) -> bytes:
    if not rows:
        return b""
    fieldnames = columns if columns is not None else list(rows[0].keys())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        formatted_row: dict[str, Any] = {}
        for col in fieldnames:
            val = row.get(col, "")
            if hasattr(val, "strftime"):
                formatted_row[col] = val.strftime("%Y-%m-%d %H:%M:%S")
            else:
                formatted_row[col] = val
        writer.writerow(formatted_row)
    return buf.getvalue().encode("utf-8")


def resolve_orders_data(
    default_csv_path: Path,
    uploaded_file: object | None,
) -> tuple[list[dict[str, Any]], dict[str, int], str, list[str]]:
    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        file_name = getattr(uploaded_file, "name", "uploaded_orders.csv")
        if not file_bytes:
            return [], {}, file_name, ["Uploaded CSV file is empty."]

        temp_csv: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                suffix=".csv",
                delete=False,
            ) as tmp:
                tmp.write(file_bytes)
                temp_csv = Path(tmp.name)

            upload_report = validate_orders_csv(temp_csv)
            if not upload_report.is_valid:
                errors = [
                    str(err)
                    for err in getattr(upload_report, "errors", ["Invalid CSV schema."])
                ]
                return [], {}, file_name, errors

            cleaned_rows, stats = load_and_clean_orders(temp_csv)
            return cleaned_rows, stats, f"Uploaded CSV ({file_name})", []
        except Exception as exc:
            return [], {}, file_name, [f"Failed to read uploaded CSV: {exc}"]
        finally:
            if temp_csv is not None and temp_csv.exists():
                temp_csv.unlink(missing_ok=True)

    if not default_csv_path.exists():
        generate_raw_orders(default_csv_path)

    base_report = validate_orders_csv(default_csv_path)
    if not base_report.is_valid:
        errors = [
            str(err)
            for err in getattr(base_report, "errors", ["Default dataset validation failed."])
        ]
        return [], {}, "Default Dataset (orders.csv)", errors

    cleaned_rows, stats = load_and_clean_orders(default_csv_path)
    return cleaned_rows, stats, "Default Dataset (orders.csv)", []


def enrich_category_rows(
    category_rows: list[dict[str, Any]],
    orders: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    completed_by_cat: dict[str, int] = {}
    for row in orders:
        if row.get("is_completed"):
            cat = str(row.get("product_category", "Unknown"))
            completed_by_cat[cat] = completed_by_cat.get(cat, 0) + 1

    enriched: list[dict[str, Any]] = []
    for item in category_rows:
        cat = str(item.get("product_category", "Unknown"))
        rev = float(item.get("realized_revenue", 0.0))
        completed_cnt = completed_by_cat.get(cat, 0)
        aov = round(rev / completed_cnt, 2) if completed_cnt > 0 else 0.0
        enriched.append(
            {
                **item,
                "completed_orders": completed_cnt,
                "avg_order_value": aov,
            }
        )
    return enriched


def segment_action_note(segment_name: str, cust_count: int, total_rev: float) -> str:
    notes = {
        "VIP": (
            f"{cust_count} customers generated {total_rev:,.2f} in realized revenue with frequent, "
            "recent completed orders. Prioritize priority fulfillment, early access, and loyalty perks."
        ),
        "Loyal": (
            f"{cust_count} customers show repeat completed orders and recent activity ({total_rev:,.2f} "
            "realized revenue). Encourage repeat category cross-sell or tier progression."
        ),
        "At Risk High-Value": (
            f"{cust_count} high-spend customers have been inactive for more than 75 days ({total_rev:,.2f} "
            "historical realized revenue). Target with direct retention outreach and tailored offers."
        ),
        "At Risk": (
            f"{cust_count} customers have exceeded 75 days since their last order ({total_rev:,.2f} "
            "realized revenue). Trigger a time-bound win-back campaign."
        ),
        "One-Time / New": (
            f"{cust_count} customers have a single completed order ({total_rev:,.2f} realized revenue). "
            "Focus on post-purchase onboarding and second-order incentives."
        ),
        "Promising": (
            f"{cust_count} customers fall between recent and repeat thresholds ({total_rev:,.2f} "
            "realized revenue). Monitor order frequency and encourage a follow-up purchase."
        ),
    }
    return notes.get(
        segment_name,
        f"{cust_count} customers in '{segment_name}' accounting for {total_rev:,.2f} realized revenue.",
    )


st.set_page_config(
    page_title="E-Commerce Customer & Order Behavior Tracker",
    layout="wide",
)

st.title("E-Commerce Customer & Order Behavior Tracker")
st.caption(
    "Revenue tracking, RFM customer segmentation, and category/monthly order analytics."
)

raw_csv_path = PROJECT_ROOT / "data" / "raw" / "orders.csv"
charts_dir = PROJECT_ROOT / "outputs" / "charts"

# Sidebar: Data Source
st.sidebar.header("Data Source")
uploaded_csv = st.sidebar.file_uploader(
    "Upload Orders CSV",
    type=["csv"],
    help="Upload a custom orders CSV file to validate and analyze.",
)

all_orders, clean_stats, active_source, upload_errors = resolve_orders_data(
    raw_csv_path,
    uploaded_csv,
)

if upload_errors:
    st.error(
        "CSV validation failed. Fix the issues below or remove the uploaded file to use the default dataset:"
    )
    for err in upload_errors:
        st.write(f"- {err}")
    st.stop()

if not all_orders:
    st.warning("No valid order rows remained after cleaning. Check your CSV values and try again.")
    st.write("Cleaning Summary:", clean_stats)
    st.stop()

st.caption(f"Source: {active_source}")

# Sidebar: Filters
st.sidebar.header("Filters")
categories = sorted({str(r["product_category"]) for r in all_orders})
regions = sorted({str(r["region"]) for r in all_orders})
statuses = sorted({str(r["order_status"]) for r in all_orders})

selected_categories = st.sidebar.multiselect(
    "Product Category", categories, default=categories
)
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

if not filtered_orders or not filtered_features:
    st.warning("No orders match the current filter selection. Adjust filters in the sidebar.")
    st.stop()

tab_overview, tab_rfm, tab_audit = st.tabs(
    ["Executive Overview", "RFM Customer Drill-Down", "Data Audit & Export"]
)

# ---------------------------------------------------------------------------
# Tab 1: Executive Overview
# ---------------------------------------------------------------------------
with tab_overview:
    ctrl_col1, ctrl_col2 = st.columns([2, 3])
    with ctrl_col1:
        primary_metric = st.selectbox(
            "Primary Focus Metric",
            ["Realized Revenue", "Order Volume", "Avg Order Value"],
            index=0,
        )
    with ctrl_col2:
        max_cats = max(1, len(summarize_by_category(filtered_orders)))
        top_n_categories = st.slider(
            "Top-N Categories Displayed",
            min_value=1,
            max_value=max_cats,
            value=min(5, max_cats),
        )

    st.caption(f"Active focus metric: {primary_metric}")

    generate_all_charts(filtered_orders, filtered_features, charts_dir)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Monthly Realized Revenue")
        st.image(str(charts_dir / "monthly_revenue.png"), use_container_width=True)
    with c2:
        st.subheader(f"Top {top_n_categories} Categories by Realized Revenue")
        st.image(str(charts_dir / "category_revenue.png"), use_container_width=True)

    st.subheader("Revenue by Customer Segment (RFM)")
    st.image(str(charts_dir / "segment_revenue.png"), use_container_width=True)

    st.divider()

    enriched_cats = enrich_category_rows(
        summarize_by_category(filtered_orders),
        filtered_orders,
    )
    if primary_metric == "Order Volume":
        enriched_cats.sort(key=lambda item: int(item.get("order_count", 0)), reverse=True)
    elif primary_metric == "Avg Order Value":
        enriched_cats.sort(
            key=lambda item: float(item.get("avg_order_value", 0.0)), reverse=True
        )
    else:
        enriched_cats.sort(
            key=lambda item: float(item.get("realized_revenue", 0.0)), reverse=True
        )

    top_category_rows = enriched_cats[:top_n_categories]
    segment_rows = summarize_segments(filtered_features)

    t1, t2 = st.columns(2)
    with t1:
        st.subheader(f"Top {top_n_categories} Category Breakdown")
        render_markdown_table(top_category_rows)
    with t2:
        st.subheader("Customer Segment Summary")
        render_markdown_table(segment_rows)


# ---------------------------------------------------------------------------
# Tab 2: RFM Customer Drill-Down
# ---------------------------------------------------------------------------
with tab_rfm:
    segment_summary = summarize_segments(filtered_features)
    available_segments = [str(row["customer_segment"]) for row in segment_summary]

    selected_segment = st.selectbox(
        "Select RFM Segment",
        available_segments,
        index=0,
    )

    segment_meta = next(
        (row for row in segment_summary if row["customer_segment"] == selected_segment),
        None,
    )
    segment_customers = [
        cust
        for cust in filtered_features
        if cust.get("customer_segment") == selected_segment
    ]
    segment_customers.sort(
        key=lambda c: float(c.get("monetary_realized", 0.0)), reverse=True
    )

    seg_count = int(segment_meta["customer_count"]) if segment_meta else len(segment_customers)
    seg_rev = (
        float(segment_meta["total_realized_revenue"])
        if segment_meta
        else round(sum(float(c.get("monetary_realized", 0.0)) for c in segment_customers), 2)
    )
    seg_recency = (
        float(segment_meta["avg_recency_days"])
        if segment_meta
        else 0.0
    )

    m1, m2, m3 = st.columns(3)
    m1.metric("Customers in Segment", f"{seg_count:,}")
    m2.metric("Segment Realized Revenue", f"{seg_rev:,.2f}")
    m3.metric("Avg Recency (Days)", f"{seg_recency:.1f}")

    st.info(segment_action_note(selected_segment, seg_count, seg_rev))

    drill_cols = [
        "customer_id",
        "customer_segment",
        "recency_days",
        "completed_count",
        "monetary_realized",
        "avg_order_value",
        "favorite_category",
        "last_order_date",
    ]
    drill_rows = [
        {col: cust.get(col, "") for col in drill_cols}
        for cust in segment_customers
    ]
    st.subheader(f"Customers in {selected_segment}")
    render_markdown_table(drill_rows)


# ---------------------------------------------------------------------------
# Tab 3: Data Audit & Export
# ---------------------------------------------------------------------------
with tab_audit:
    st.subheader("Cleaning Summary")
    st.write(clean_stats)

    st.subheader("Export Filtered Data (CSV)")
    order_export_cols = [
        "order_id",
        "customer_id",
        "order_date",
        "order_month",
        "product_category",
        "region",
        "order_status",
        "quantity",
        "unit_price",
        "discount_pct",
        "gross_amount",
        "discount_amount",
        "net_amount",
        "realized_revenue",
    ]
    segment_export_cols = [
        "customer_id",
        "customer_segment",
        "recency_days",
        "tenure_days",
        "order_count",
        "completed_count",
        "is_repeat_customer",
        "monetary_realized",
        "avg_order_value",
        "total_completed_items",
        "avg_discount_pct",
        "favorite_category",
        "last_order_date",
    ]

    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        st.download_button(
            label="Download Filtered Orders CSV",
            data=rows_to_csv_bytes(filtered_orders, order_export_cols),
            file_name="filtered_orders.csv",
            mime="text/csv",
            disabled=not filtered_orders,
        )
    with dl_col2:
        st.download_button(
            label="Download RFM Customer Segments CSV",
            data=rows_to_csv_bytes(filtered_features, segment_export_cols),
            file_name="rfm_customer_segments.csv",
            mime="text/csv",
            disabled=not filtered_features,
        )

    st.subheader("Monthly Order & Revenue Summary")
    render_markdown_table(summarize_by_month(filtered_orders))

    st.subheader("Filtered Orders Sample (First 25 Rows)")
    order_preview_cols = [
        "order_id",
        "customer_id",
        "order_date",
        "product_category",
        "region",
        "order_status",
        "quantity",
        "net_amount",
        "realized_revenue",
    ]
    preview_rows = [
        {
            col: (
                row[col].strftime("%Y-%m-%d %H:%M:%S")
                if col == "order_date" and hasattr(row.get(col), "strftime")
                else row.get(col, "")
            )
            for col in order_preview_cols
        }
        for row in filtered_orders[:25]
    ]
    render_markdown_table(preview_rows)