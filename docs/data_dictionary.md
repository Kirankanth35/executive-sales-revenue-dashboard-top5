
# Data Dictionary

## fact_sales_cohorts.csv

| Column | Description |
|---|---|
| cohort_id | Unique modeled cohort row identifier. |
| date/year/month/month_name | Monthly time dimension. |
| company/ticker/fiscal_year | Company identity and fiscal-year anchor. |
| region | Business geography dimension. |
| product_category | Company product/service category. |
| product_name | Modeled product/service line inside category. |
| customer_segment | Modeled customer segment. |
| gross_sales_m | Revenue before discount, USD millions. |
| discount_pct | Modeled discount percentage. |
| discount_amount_m | Modeled discount amount, USD millions. |
| revenue_m | Net revenue after discount, USD millions. Reconciles to official annual revenue by company. |
| gross_profit_m | Modeled gross profit, USD millions. Reconciles to official gross profit by company where possible. |
| gross_margin_pct | Gross profit divided by revenue. |
| orders | Modeled order count. |
| aov_usd | Average order value in USD. |
| customer_count | Modeled unique customer count for the cohort. |
| source_status | Indicates whether the value is official, modeled, or reconciled. |

## Key design principle

The project separates official annual-report metrics from modeled BI metrics. This makes the dashboard realistic enough for a Business Analyst portfolio while avoiding false claims that private order-level company data is public.
