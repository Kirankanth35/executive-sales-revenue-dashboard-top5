import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_revenue_reconciliation():
    official = pd.read_csv(ROOT / 'data/raw/company_financials_official.csv')
    fact = pd.read_csv(ROOT / 'data/processed/fact_sales_cohorts.csv')
    modeled = fact.groupby('company')['revenue_m'].sum().reset_index()
    merged = modeled.merge(official[['company','official_revenue_m']], on='company')
    merged['variance'] = (merged['revenue_m'] - merged['official_revenue_m']).abs()
    assert (merged['variance'] < 0.01).all()

def test_required_outputs_exist():
    required = [
        'outputs/figures/00_executive_kpi_dashboard.png',
        'outputs/figures/14_tableau_powerbi_style_dashboard.png',
        'outputs/excel/Executive_Sales_Revenue_Dashboard_Top5.xlsx',
        'sql/01_create_schema.sql',
        'docs/powerbi_tableau_guide.md',
    ]
    for path in required:
        assert (ROOT / path).exists()
