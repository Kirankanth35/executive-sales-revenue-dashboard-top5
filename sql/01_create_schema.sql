
-- Executive Sales & Revenue Dashboard: Star Schema
-- Dialect: PostgreSQL / compatible SQL, easily adaptable to BigQuery, Snowflake, SQL Server.

CREATE TABLE dim_company (
    company TEXT PRIMARY KEY,
    ticker TEXT,
    fiscal_year TEXT,
    period_end DATE,
    industry TEXT,
    official_revenue_m NUMERIC,
    official_gross_profit_m NUMERIC,
    official_operating_income_m NUMERIC,
    official_net_income_m NUMERIC,
    source_url TEXT
);

CREATE TABLE dim_date (
    date DATE PRIMARY KEY,
    year INT,
    month INT,
    month_name TEXT,
    quarter TEXT
);

CREATE TABLE dim_region (
    company TEXT,
    region TEXT,
    region_revenue_m NUMERIC,
    source_quality TEXT
);

CREATE TABLE dim_product_category (
    company TEXT,
    product_category TEXT,
    category_revenue_m NUMERIC,
    source_quality TEXT
);

CREATE TABLE dim_customer_segment (
    customer_segment TEXT PRIMARY KEY,
    mix_weight NUMERIC,
    base_aov NUMERIC,
    default_discount_pct NUMERIC
);

CREATE TABLE fact_sales_cohorts (
    cohort_id TEXT PRIMARY KEY,
    date DATE,
    year INT,
    month INT,
    month_name TEXT,
    company TEXT,
    ticker TEXT,
    fiscal_year TEXT,
    region TEXT,
    product_category TEXT,
    product_name TEXT,
    customer_segment TEXT,
    gross_sales_m NUMERIC,
    discount_pct NUMERIC,
    discount_amount_m NUMERIC,
    revenue_m NUMERIC,
    gross_profit_m NUMERIC,
    gross_margin_pct NUMERIC,
    orders BIGINT,
    aov_usd NUMERIC,
    customer_count BIGINT,
    source_status TEXT
);
