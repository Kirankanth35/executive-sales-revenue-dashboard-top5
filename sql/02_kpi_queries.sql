
-- KPI Queries for Executive Sales & Revenue Dashboard

-- 1. Company-level KPI summary
SELECT
    company,
    ROUND(SUM(revenue_m), 2) AS revenue_m,
    ROUND(SUM(gross_profit_m), 2) AS gross_profit_m,
    ROUND(SUM(gross_profit_m) / NULLIF(SUM(revenue_m), 0), 4) AS gross_margin_pct,
    SUM(orders) AS orders,
    ROUND((SUM(revenue_m) * 1000000) / NULLIF(SUM(orders), 0), 2) AS aov_usd,
    SUM(customer_count) AS customer_count,
    ROUND(SUM(discount_amount_m), 2) AS discount_amount_m
FROM fact_sales_cohorts
GROUP BY company
ORDER BY revenue_m DESC;

-- 2. Monthly revenue and profit trend
SELECT
    date,
    company,
    ROUND(SUM(revenue_m), 2) AS revenue_m,
    ROUND(SUM(gross_profit_m), 2) AS gross_profit_m,
    ROUND(SUM(gross_profit_m) / NULLIF(SUM(revenue_m), 0), 4) AS gross_margin_pct,
    SUM(orders) AS orders,
    ROUND((SUM(revenue_m) * 1000000) / NULLIF(SUM(orders), 0), 2) AS aov_usd
FROM fact_sales_cohorts
GROUP BY date, company
ORDER BY date, company;

-- 3. Region and category profitability
SELECT
    company,
    region,
    product_category,
    ROUND(SUM(revenue_m), 2) AS revenue_m,
    ROUND(SUM(gross_profit_m), 2) AS gross_profit_m,
    ROUND(SUM(gross_profit_m) / NULLIF(SUM(revenue_m), 0), 4) AS gross_margin_pct
FROM fact_sales_cohorts
GROUP BY company, region, product_category
ORDER BY company, revenue_m DESC;

-- 4. Top and bottom products
WITH product_kpis AS (
    SELECT
        company,
        product_category,
        product_name,
        ROUND(SUM(revenue_m), 2) AS revenue_m,
        ROUND(SUM(gross_profit_m), 2) AS gross_profit_m,
        ROUND(SUM(gross_profit_m) / NULLIF(SUM(revenue_m), 0), 4) AS gross_margin_pct,
        SUM(orders) AS orders
    FROM fact_sales_cohorts
    GROUP BY company, product_category, product_name
)
SELECT *
FROM product_kpis
ORDER BY gross_profit_m DESC
LIMIT 20;
