# E-Commerce Customer & Order Behavior Tracker

An end-to-end Python analytics application for understanding e-commerce
sales performance and customer purchasing behaviour. The project
validates and cleans transaction data, calculates revenue metrics,
engineers customer-level RFM features, identifies behavioural segments,
and presents business insights through an interactive Streamlit
dashboard.

## Overview

E-commerce businesses generate large volumes of order data, but raw
transactions do not automatically explain how the business is performing
or how customers behave.

This project transforms raw order records into structured analytics that
help users:

-   Monitor order volume, realized revenue, and average order value.
-   Compare performance across product categories, regions, and months.
-   Understand customer purchasing patterns using RFM analysis.
-   Identify customer groups that may benefit from retention or growth
    strategies.
-   Inspect data-quality results and export filtered datasets for
    further analysis.

> **Scope:** This is an analytics and reporting application. It does not
> process payments, manage product inventory, or place customer orders.

## Key Features

### 1. Data ingestion, validation, and cleaning

-   Loads transaction data from CSV files or generates a synthetic
    dataset for demonstration.
-   Validates the required CSV schema, timestamps, numeric fields, and
    permitted category, status, and region values.
-   Removes duplicate and invalid records according to the project's
    cleaning rules.
-   Calculates net order value and realized revenue.
-   Counts only `Completed` orders towards realized revenue.

### 2. Customer behaviour analysis with RFM

The project calculates customer-level RFM metrics:

  -----------------------------------------------------------------------
  Metric                              Meaning
  ----------------------------------- -----------------------------------
  **Recency**                         Number of days since the customer's
                                      most recent qualifying purchase

  **Frequency**                       Number of qualifying completed
                                      orders

  **Monetary**                        Total realized spend from
                                      qualifying completed orders
  -----------------------------------------------------------------------

Customers are assigned behavioural segments using the project's scoring
and segmentation rules:

-   VIP
-   Loyal
-   At Risk High-Value
-   At Risk
-   One-Time / New
-   Promising

The dashboard recalculates the displayed metrics based on the active
filters. RFM calculations should use a clearly defined qualifying-order
population and a consistent analysis reference date.

### 3. Interactive Streamlit dashboard

The dashboard is organised into three sections.

**Executive Overview** - KPI cards for key business metrics. - Sidebar
filters for product category, region, and order status. - CSV upload for
analysing a custom dataset. - Focus metric selector: Realized Revenue,
Order Volume, or Average Order Value. - Top-N category control. -
Monthly, category, and customer-segment visualisations.

**RFM Customer Drill-Down** - Select and inspect a customer segment. -
Review cohort-level metrics. - View customer-level RFM information. -
Read retention or growth action notes associated with each segment.

**Data Audit & Export** - Review data-cleaning summary statistics. -
Inspect monthly order and revenue breakdowns. - Download filtered order
records. - Download customer RFM segment reports.

## Project Architecture

``` text
ecommerce-behavior-tracker/
├── app.py                  # Streamlit dashboard and user interface
├── requirements.txt        # Project dependencies
├── data/
│   ├── raw/                # Raw or generated order datasets
│   └── processed/          # Cleaned orders and customer feature exports
├── outputs/
│   └── charts/             # Generated Matplotlib visualisations
├── src/
│   ├── data_loader.py      # Synthetic data generation and CSV validation
│   ├── cleaner.py          # Data cleaning and revenue calculations
│   ├── features.py         # Customer RFM features and segmentation
│   ├── analytics.py        # KPI and business-summary calculations
│   └── charts.py           # Matplotlib chart generation
└── tests/
    └── test_pipeline.py    # Automated pipeline tests
```

## Technology Stack

  -----------------------------------------------------------------------
  Technology                          Purpose
  ----------------------------------- -----------------------------------
  Python 3                            Core programming language

  Standard library (`csv`,            CSV processing, date handling,
  `datetime`, `collections`,          aggregation, and statistical
  `statistics`)                       calculations

  NumPy                               Numerical operations

  Matplotlib                          Data visualisation

  Streamlit                           Interactive dashboard

  pytest                              Automated testing
  -----------------------------------------------------------------------

### Design approach

The application uses lightweight Python data structures and the standard
library for much of its data processing. It intentionally avoids
`pandas` and `seaborn` to keep the dependency footprint small and
demonstrate data handling with core Python tools.

## Custom CSV Data Format

Uploaded datasets must contain the following **nine column headers**,
using these exact names:

``` csv
order_id,customer_id,order_date,product_category,quantity,unit_price,discount_pct,order_status,region
```

### Field requirements

  Column               Requirement
  -------------------- -------------------------------------------
  `order_id`           Order identifier
  `customer_id`        Customer identifier
  `order_date`         Timestamp in `YYYY-MM-DD HH:MM:SS` format
  `product_category`   One of the allowed product categories
  `quantity`           Numeric value greater than 0
  `unit_price`         Numeric value greater than 0
  `discount_pct`       Numeric value from 0 to 100, inclusive
  `order_status`       One of the allowed order statuses
  `region`             One of the allowed regions

**Example timestamp:** `2026-02-10 10:15:00`

### Allowed values

  -----------------------------------------------------------------------
  Field                               Accepted values
  ----------------------------------- -----------------------------------
  `product_category`                  `Electronics`, `Apparel`, `Home`,
                                      `Beauty`, `Books`

  `order_status`                      `Completed`, `Cancelled`,
                                      `Returned`

  `region`                            `North`, `South`, `East`, `West`
  -----------------------------------------------------------------------

Rows that do not satisfy the project's validation rules are handled by
the data-cleaning pipeline.

## Revenue Definitions

To keep business metrics interpretable, the project distinguishes
between order value and realized revenue.

-   **Gross order value:** `quantity × unit_price`
-   **Net order value:** `gross order value × (1 − discount_pct / 100)`
-   **Realized revenue:** Net order value counted only for orders with
    status `Completed`

These definitions do not represent profit. Profit cannot be calculated
unless cost and other relevant expense data are available.

## Getting Started

### Prerequisites

-   Python 3 installed.
-   Git (optional, for cloning the repository).

### 1. Clone the repository

``` bash
git clone https://github.com/Gopinathzues/ecommerce-behavior-tracker.git
cd ecommerce-behavior-tracker
```

If you already have the project locally, open a terminal in the project
root directory.

### 2. Create a virtual environment

``` bash
python -m venv .venv
```

Activate it using the command for your operating system.

**Windows PowerShell**

``` powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

``` bash
source .venv/bin/activate
```

### 3. Install dependencies

``` bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Run the automated tests

``` bash
python -m pytest -v
```

### 5. Launch the dashboard

``` bash
streamlit run app.py
```

Streamlit will display a local URL in the terminal. Open that URL in
your browser to use the dashboard.

## Testing

The project includes automated tests for the data-processing pipeline.
Run the test suite from the repository root:

``` bash
python -m pytest -v
```

Tests should cover the expected behaviour of data validation, cleaning,
revenue calculations, customer feature engineering, and analytics.
Update or extend the tests whenever business rules or supported input
formats change.

## Limitations and Assumptions

-   Results depend on the quality and completeness of the uploaded
    transaction data.
-   The accepted categories, regions, and order statuses are restricted
    to the values listed in this README unless the validation rules are
    extended.
-   Realized revenue is based on completed orders and does not include
    operating costs, payment fees, or product costs.
-   RFM segment labels depend on the scoring thresholds implemented in
    the project.
-   If customer metrics are recalculated under dashboard filters, the
    selected population and interpretation of each metric should be made
    explicit. In particular, filtering orders can change a customer's
    observed frequency, monetary value, and recency.

## Future Enhancements

Potential improvements include:

-   Additional data-quality and edge-case tests.
-   Configurable RFM scoring thresholds and analysis dates.
-   Customer cohort and repeat-purchase analysis.
-   More detailed export options and downloadable reports.
-   Support for configurable categories, regions, and order statuses.

## Author

**Gopinath**\
B.Tech Information Technology

------------------------------------------------------------------------

*This project was developed as a Python data analytics project to
demonstrate data processing, business analysis, customer segmentation,
visualisation, testing, and dashboard development.*
