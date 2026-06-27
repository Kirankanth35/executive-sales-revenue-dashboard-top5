
-- Discount Impact on Profit

SELECT
    company,
    CASE
        WHEN discount_pct <= 0.03 THEN '0-3%'
        WHEN discount_pct <= 0.07 THEN '3-7%'
        WHEN discount_pct <= 0.12 THEN '7-12%'
        WHEN discount_pct <= 0.18 THEN '12-18%'
        WHEN discount_pct <= 0.25 THEN '18-25%'
        ELSE '25%+'
    END AS discount_bucket,
    ROUND(SUM(gross_sales_m), 2) AS gross_sales_m,
    ROUND(SUM(discount_amount_m), 2) AS discount_amount_m,
    ROUND(SUM(revenue_m), 2) AS net_revenue_m,
    ROUND(SUM(gross_profit_m), 2) AS gross_profit_m,
    ROUND(SUM(gross_profit_m) / NULLIF(SUM(revenue_m), 0), 4) AS gross_margin_pct,
    SUM(orders) AS orders
FROM fact_sales_cohorts
GROUP BY company, discount_bucket
ORDER BY company, discount_bucket;
