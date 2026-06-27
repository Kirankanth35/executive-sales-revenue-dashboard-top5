
# Power BI / Tableau Build Guide

## Data imports

Import these CSV files from `data/processed/`:

- `fact_sales_cohorts.csv`
- `dim_company.csv`
- `dim_date.csv`
- `dim_region.csv`
- `dim_product_category.csv`
- `dim_customer_segment.csv`
- `kpi_summary_company.csv`
- `monthly_kpi_trends.csv`
- `product_performance.csv`
- `discount_impact_summary.csv`

## Recommended model

Use a star schema:

- Fact table: `fact_sales_cohorts`
- Dimensions: `dim_company`, `dim_date`, `dim_region`, `dim_product_category`, `dim_customer_segment`

## Core measures

```DAX
Revenue = SUM(fact_sales_cohorts[revenue_m])
Gross Profit = SUM(fact_sales_cohorts[gross_profit_m])
Gross Margin % = DIVIDE([Gross Profit], [Revenue])
Orders = SUM(fact_sales_cohorts[orders])
Customers = SUM(fact_sales_cohorts[customer_count])
AOV = DIVIDE([Revenue] * 1000000, [Orders])
Discount Amount = SUM(fact_sales_cohorts[discount_amount_m])
Discount Rate % = DIVIDE(SUM(fact_sales_cohorts[discount_amount_m]), SUM(fact_sales_cohorts[gross_sales_m]))
```

## Suggested report pages

1. **Executive Summary**: KPI cards, revenue/profit by company, monthly revenue trend, recommendation text.
2. **Region & Category**: region heatmap, category revenue mix, margin by category.
3. **Product Performance**: top and bottom products, product-level revenue and margin scatter.
4. **Discount Impact**: discount bucket margin, discount leakage by company, discount vs margin scatter.
5. **Customer Segments**: AOV, orders, customer count, revenue contribution, and margin by segment.

## Design rules inspired by Tableau visualization best practices

- Put the most important KPI cards at the top left.
- Use one primary business question per page.
- Use consistent colors for revenue, profit, margin, and discount.
- Avoid chart clutter; label only the most important points.
- Always include a recommendation or interpretation panel, not just visuals.
