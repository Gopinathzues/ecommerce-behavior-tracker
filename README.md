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