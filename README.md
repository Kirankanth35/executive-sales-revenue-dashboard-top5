
# Executive Sales & Revenue Dashboard — Top 5 Company BI Analytics Project

![Executive Dashboard](outputs/figures/00_executive_kpi_dashboard.png)

## Project Summary

This repository is a GitHub-ready **Business Analyst / Business Intelligence Analyst portfolio project** that builds an end-to-end Executive Sales & Revenue Dashboard across five major companies:

- Walmart
- Amazon
- Apple
- Costco
- Microsoft

The project combines **official annual-report financial data** with a transparent **modeled operational analytics layer** to create a complete dashboard dataset containing revenue, gross profit, gross margin, orders, average order value, customer count, region, product category, customer segment, monthly trends, top/bottom products, discount impact, and executive recommendations.

This project is intentionally designed to stand out because it does not stop at visuals. It includes:

- Python data pipeline
- SQL schema and KPI queries
- Excel dashboard workbook
- Power BI / Tableau build guide
- star-schema data model
- executive recommendations
- source catalog
- data quality report
- professional PNG dashboard outputs
- README documentation

---

## Why This Project Matters

Most BI dashboards show charts. A strong Business Analyst project shows how data supports real business decisions.

This project answers questions an executive team would care about:

1. Which companies generate the most revenue and profit?
2. Which product categories drive the strongest margin?
3. Which regions contribute the most revenue?
4. Which products are top and bottom performers?
5. How do discounts affect profit?
6. Which customer segments create the strongest business value?
7. What recommendations should leadership act on?

---

## Important Data Integrity Note

This project is built with two layers:

### 1. Official Financial Anchor Layer

Official company metrics such as annual revenue, gross profit, operating income, and net income are sourced from annual reports or Form 10-K filings.

### 2. Modeled BI Operating Layer

The following fields are modeled because companies do not publicly disclose a complete order-level dataset across all requested dimensions:

- orders
- AOV
- customer count
- monthly trend allocation
- customer segment
- product-level detail below public reporting categories
- discount rate
- discount impact

The modeled data is reconciled to official annual revenue and gross profit totals so the project stays realistic, portfolio-ready, and honest.

---

## Portfolio KPIs

| KPI | Value |
|---|---:|
| Total Revenue | $2,204.7B |
| Gross Profit | $853.7B |
| Gross Margin | 38.7% |
| Modeled Orders | 16.63B |
| Modeled Customers | 5.56B |

---

## Business Requirements Covered

The project includes every requested dashboard requirement:

| Requirement | Included? | Output |
|---|---|---|
| Revenue | Yes | KPI Summary, Excel, PNG charts, SQL |
| Profit | Yes | Gross profit + official operating/net income |
| Margin | Yes | Gross margin %, operating margin %, net margin % |
| Orders | Yes | Modeled order count by company/month/product/segment |
| AOV | Yes | Revenue divided by modeled orders |
| Customer count | Yes | Modeled customer count by company/month/segment |
| Region | Yes | Region-level revenue and margin |
| Product category | Yes | Company category analysis |
| Customer segment | Yes | Segment KPI analysis |
| Monthly trends | Yes | Monthly revenue, profit, orders, AOV |
| Top/bottom products | Yes | Product performance output |
| Discount impact | Yes | Discount bucket analysis and scatterplots |
| Executive summary | Yes | `outputs/reports/executive_summary.md` |
| Recommendations | Yes | `data/processed/executive_recommendations.csv` |
| SQL | Yes | `sql/` folder |
| Excel | Yes | `outputs/excel/Executive_Sales_Revenue_Dashboard_Top5.xlsx` |
| Power BI/Tableau | Yes | CSV extracts + `docs/powerbi_tableau_guide.md` |
| Python | Yes | `src/run_pipeline.py` |
| HTML | No | This project intentionally does not generate HTML files |

---

## Research / Business Questions

### Question 1: Which companies and product categories create the strongest revenue and margin performance?

This question helps leaders understand whether growth is coming from scale, margin quality, or both. It also helps separate low-margin traffic-driving categories from high-margin profit engines.

### Question 2: How do region, customer segment, and product category mix affect business performance?

This question helps identify which regions and customer groups deserve investment, benchmarking, or process improvement.

### Question 3: How does discounting affect profit, and where should leadership tighten discount governance?

This question helps leaders identify discount leakage, margin compression, and opportunities to improve profitability without sacrificing strategic revenue.

---

## Folder Structure

```text
executive_sales_revenue_dashboard_top5_project/
│
├── README.md
├── requirements.txt
├── LICENSE
├── .gitignore
│
├── config/
│   └── project_config.yaml
│
├── data/
│   ├── raw/
│   │   ├── company_financials_official.csv
│   │   ├── company_category_revenue.csv
│   │   ├── company_region_revenue.csv
│   │   ├── source_catalog.csv
│   │   └── assumption_catalog.csv
│   │
│   └── processed/
│       ├── fact_sales_cohorts.csv
│       ├── dim_company.csv
│       ├── dim_date.csv
│       ├── dim_region.csv
│       ├── dim_product_category.csv
│       ├── dim_customer_segment.csv
│       ├── kpi_summary_company.csv
│       ├── monthly_kpi_trends.csv
│       ├── revenue_profit_by_region.csv
│       ├── revenue_profit_by_category.csv
│       ├── customer_segment_kpis.csv
│       ├── product_performance.csv
│       ├── discount_impact_summary.csv
│       └── executive_recommendations.csv
│
├── outputs/
│   ├── figures/
│   │   ├── 00_executive_kpi_dashboard.png
│   │   ├── 01_company_revenue_profit_margin.png
│   │   ├── 02_monthly_revenue_trends_by_company.png
│   │   ├── 03_region_revenue_heatmap.png
│   │   ├── 04_product_category_revenue_heatmap.png
│   │   ├── 05_top_bottom_performing_products.png
│   │   ├── 06_discount_rate_vs_margin_scatter.png
│   │   ├── 07_discount_bucket_margin_by_company.png
│   │   ├── 08_customer_segment_aov_margin_bubble.png
│   │   ├── 09_monthly_orders_aov_trends.png
│   │   ├── 10_gross_margin_benchmark.png
│   │   ├── 11_regional_revenue_static_map.png
│   │   ├── 12_revenue_scale_margin_matrix.png
│   │   ├── 13_executive_recommendation_matrix.png
│   │   ├── 14_tableau_powerbi_style_dashboard.png
│   │   └── 15_star_schema_data_model.png
│   │
│   ├── excel/
│   │   └── Executive_Sales_Revenue_Dashboard_Top5.xlsx
│   │
│   └── reports/
│       ├── executive_summary.md
│       └── data_quality_report.md
│
├── sql/
│   ├── 01_create_schema.sql
│   ├── 02_kpi_queries.sql
│   └── 03_discount_profit_analysis.sql
│
├── docs/
│   ├── data_dictionary.md
│   ├── powerbi_tableau_guide.md
│   └── assumptions_and_limitations.md
│
├── src/
│   └── run_pipeline.py
│
└── tests/
    └── test_reconciliation.py
```

---

## Visual Outputs

### Executive Dashboard

![Executive KPI Dashboard](outputs/figures/00_executive_kpi_dashboard.png)

### Tableau / Power BI Style Dashboard

![Tableau PowerBI Style Dashboard](outputs/figures/14_tableau_powerbi_style_dashboard.png)

### Company Revenue and Profit

![Company Revenue and Profit](outputs/figures/01_company_revenue_profit_margin.png)

### Monthly Trends

![Monthly Trends](outputs/figures/02_monthly_revenue_trends_by_company.png)

### Region Heatmap

![Region Heatmap](outputs/figures/03_region_revenue_heatmap.png)

### Product Category Heatmap

![Category Heatmap](outputs/figures/04_product_category_revenue_heatmap.png)

### Top and Bottom Products

![Top Bottom Products](outputs/figures/05_top_bottom_performing_products.png)

### Discount Impact

![Discount Scatter](outputs/figures/06_discount_rate_vs_margin_scatter.png)

![Discount Bucket Margin](outputs/figures/07_discount_bucket_margin_by_company.png)

### Customer Segment Strategy

![Customer Segment Bubble](outputs/figures/08_customer_segment_aov_margin_bubble.png)

### Data Model

![Star Schema Data Model](outputs/figures/15_star_schema_data_model.png)

---

## Key Insights

### 1. Revenue scale and margin quality are different stories

Walmart and Amazon lead the portfolio in revenue scale. Microsoft and Apple lead in margin quality. This shows why executives should not look at revenue alone.

### 2. Services, cloud, software, and advertising are strong profit engines

Higher-margin categories such as cloud, services, productivity software, subscription services, and advertising have stronger modeled margin profiles than low-margin retail categories.

### 3. Discounting needs governance

Discounting can support demand, but unmanaged discounting can compress gross margin. This dashboard highlights where high-discount cohorts should require approval, ROI tracking, or better segmentation.

### 4. Regional benchmarking can improve decisions

North America is the largest modeled region, but the dashboard also shows meaningful international exposure. Leaders can use top regions as operating benchmarks.

### 5. AOV and customer count tell different growth stories

A business can grow through higher order volume, higher AOV, more customers, or better customer mix. The dashboard separates these drivers instead of hiding them inside revenue.

---

## Executive Recommendations

1. **Protect high-margin categories** such as cloud, services, software, advertising, and subscription products.
2. **Create discount governance rules** for high-discount cohorts and require ROI validation.
3. **Benchmark leading regions** and transfer successful commercial practices to underperforming geographies.
4. **Separate strategic low-margin products from avoidable margin drag** to avoid cutting products that drive traffic or ecosystem value.
5. **Build a monthly KPI review cadence** covering revenue, gross profit, margin, orders, AOV, customer count, and discount leakage.

---

## How to Run the Project

### 1. Clone the repository

```bash
git clone https://github.com/your-username/executive-sales-revenue-dashboard-top5.git
cd executive-sales-revenue-dashboard-top5
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install requirements

```bash
pip install -r requirements.txt
```

### 4. Run the pipeline

```bash
python src/run_pipeline.py
```

### 5. Open the Excel dashboard

```text
outputs/excel/Executive_Sales_Revenue_Dashboard_Top5.xlsx
```

---

## SQL Skills Demonstrated

This project includes SQL scripts for:

- schema creation
- fact/dimension model design
- KPI aggregation
- revenue and margin reporting
- monthly trend analysis
- product performance ranking
- discount bucket analysis

Example metrics calculated in SQL:

- Revenue
- Gross Profit
- Gross Margin %
- Orders
- AOV
- Customer Count
- Discount Rate
- Discount Amount

---

## Excel Skills Demonstrated

The Excel workbook includes:

- executive dashboard sheet
- KPI summary
- monthly trends
- region analysis
- category analysis
- product performance
- discount impact
- recommendations
- sources
- fact sample

This helps demonstrate Excel reporting, executive layout design, charting, formatting, and stakeholder-ready presentation.

---

## Power BI / Tableau Skills Demonstrated

The project is prepared for BI tools through:

- clean CSV extracts
- star schema model
- clear KPI definitions
- data dictionary
- Power BI / Tableau build guide
- dashboard page recommendations
- measure definitions

Recommended Power BI pages:

1. Executive Summary
2. Region and Category Performance
3. Product Performance
4. Discount Impact
5. Customer Segment Strategy

---

## Python Skills Demonstrated

- pandas data modeling
- NumPy simulation and reproducibility
- financial reconciliation
- cohort dataset generation
- KPI aggregation
- data quality checks
- static dashboard generation
- Excel export
- Markdown report generation
- project automation

---

## Resume Bullet Ideas

- Built an end-to-end Executive Sales & Revenue Dashboard using Python, SQL, Excel, and BI-ready data modeling across five major companies, analyzing revenue, profit, margin, orders, AOV, customer count, product performance, and discount impact.
- Developed a star-schema analytics dataset with fact and dimension tables, SQL KPI queries, Excel dashboards, and executive recommendations to support revenue growth and margin optimization decisions.
- Created 16 professional visualizations and an Excel reporting workbook that translate official annual-report financial data and modeled operational data into business insights for leadership decision-making.

---

## GitHub Description

```text
Executive Sales & Revenue Dashboard project using Python, SQL, Excel, and BI-ready data modeling across Walmart, Amazon, Apple, Costco, and Microsoft. Includes revenue, profit, margin, orders, AOV, customer count, regions, categories, discount impact, dashboards, and executive recommendations.
```

---

## Suggested GitHub Topics

```text
business-analytics
business-intelligence
sales-dashboard
revenue-analytics
python
sql
excel
powerbi
tableau
data-visualization
kpi-dashboard
executive-dashboard
financial-analysis
portfolio-project
```

---

## Sources

See `data/raw/source_catalog.csv` for the full source catalog.

Key official sources used:

- Walmart FY2025 Form 10-K
- Amazon FY2024 Form 10-K
- Apple FY2024 Form 10-K
- Costco FY2024 Annual Report
- Microsoft FY2024 Annual Report

---

## Project Owner

**Kiran Kanth Madigani**  
Business Analytics | Business Analyst | BI Analyst | Python | SQL | Power BI | Tableau | Excel
