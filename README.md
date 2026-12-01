# E-Commerce Customer & Order Behavior Tracker

An end-to-end Python analytics project built to track e-commerce order revenue, clean raw transaction records, engineer customer RFM (Recency, Frequency, Monetary) behavior features, generate visual reports, and inspect metrics via an interactive Streamlit dashboard.

## Project Architecture

```text
ecommerce-behavior-tracker/
├── app.py                  # Interactive Streamlit dashboard
├── requirements.txt        # Python dependencies
├── data/
│   ├── raw/                # Raw / generated order datasets (orders.csv)
│   └── processed/          # Cleaned order and customer feature exports
├── outputs/
│   └── charts/             # Generated Matplotlib PNG visualizations
├── src/
│   ├── data_loader.py      # Synthetic data generator & CSV schema validator
│   ├── cleaner.py          # Deduplication, validation & revenue calculations
│   ├── features.py         # Customer RFM & behavioral segmentation
│   ├── analytics.py        # KPIs and category/monthly/segment summaries
│   └── charts.py           # Matplotlib chart generation
└── tests/
    └── test_pipeline.py    # Automated pytest unit & pipeline tests

## Tech Stack & Design Constraints

* **Language & Core Libraries:** Python 3, `numpy`, `matplotlib`, `streamlit`, `pytest`
* **Lightweight Architecture:** Built with pure-Python data structures (`csv`, `datetime`, `collections`, `statistics`) alongside `numpy` and `matplotlib`—with **zero `pandas` or `seaborn` dependencies**.

## Key Features

* **Schema Validation & Cleaning (`src/data_loader.py`, `src/cleaner.py`):** Validates required CSV columns, numeric bounds, allowed category/status/region values, and `%Y-%m-%d %H:%M:%S` timestamps; removes duplicates and invalid rows; and computes net and realized revenue (`Completed` orders only).
* **RFM Customer Segmentation (`src/features.py`, `src/analytics.py`):** Engineers customer-level recency, frequency, and realized monetary features to classify segments (`VIP`, `Loyal`, `At Risk High-Value`, `At Risk`, `One-Time / New`, `Promising`) and recalculate KPIs dynamically under active filters.
* **Interactive 3-Tab Dashboard (`app.py`):**
  * **Executive Overview:** Top 5 KPI cards, sidebar filters (`Product Category`, `Region`, `Order Status`), custom CSV uploader, primary focus metric selector (`Realized Revenue`, `Order Volume`, `Avg Order Value`), `Top-N Categories` slider, and monthly, category, and segment charts.
  * **RFM Customer Drill-Down:** Segment selector displaying cohort metrics, tailored retention/growth action notes, and customer-level RFM tables.
  * **Data Audit & Export:** Cleaning summary stats, monthly order/revenue breakdowns, and one-click CSV downloads for filtered orders and RFM customer segments using Python's `csv` module.

## Custom CSV Schema

Uploaded CSV files must include these exact 9 headers on row 1:

```text
order_id,customer_id,order_date,product_category,quantity,unit_price,discount_pct,order_status,region

```

* **Timestamp format:** `YYYY-MM-DD HH:MM:SS` (e.g., `2026-02-10 10:15:00`)
* **Allowed values:**
* `product_category`: `Electronics`, `Apparel`, `Home`, `Beauty`, `Books`
* `order_status`: `Completed`, `Cancelled`, `Returned`
* `region`: `North`, `South`, `East`, `West`


* **Numeric rules:** `quantity > 0`, `unit_price > 0`, and `0 <= discount_pct <= 100`.

## Quickstart

1. **Create and activate a virtual environment, then install dependencies:**
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt

```


2. **Run the automated test suite:**
```bash
python -m pytest -v

```


3. **Launch the Streamlit dashboard:**
```bash
streamlit run app.py

```