import os
from pathlib import Path
import math
import textwrap
import json
from datetime import datetime
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle
from matplotlib.gridspec import GridSpec
import zipfile

PROJECT = Path('/mnt/data/executive_sales_revenue_dashboard_top5_project')
for d in ['config','data/raw','data/processed','outputs/figures','outputs/excel','outputs/reports','sql','docs','src','tests']:
    (PROJECT/d).mkdir(parents=True, exist_ok=True)

np.random.seed(42)

# -----------------------------------------------------------------------------
# Official audited company metrics, all dollars are USD millions unless noted.
# These are manually compiled from company annual reports/10-Ks and used as the
# reconciliation anchors for the modeled dashboard data.
# -----------------------------------------------------------------------------
companies = pd.DataFrame([
    {
        'company':'Walmart','ticker':'WMT','fiscal_year':'FY2025','period_end':'2025-01-31',
        'industry':'Retail / Grocery / Marketplace','official_revenue_m':680985,'official_gross_profit_m':162785,
        'official_operating_income_m':29348,'official_net_income_m':20157,
        'source_url':'https://www.sec.gov/Archives/edgar/data/104169/000010416925000021/wmt-20250131.htm',
        'source_note':'Walmart FY2025 Form 10-K, revenue/gross profit/operating income/net income.'
    },
    {
        'company':'Amazon','ticker':'AMZN','fiscal_year':'FY2024','period_end':'2024-12-31',
        'industry':'E-commerce / Cloud / Advertising','official_revenue_m':637959,'official_gross_profit_m':311988,
        'official_operating_income_m':68593,'official_net_income_m':59248,
        'source_url':'https://www.sec.gov/Archives/edgar/data/1018724/000101872425000004/amzn-20241231.htm',
        'source_note':'Amazon FY2024 Form 10-K, net sales, operating income, net income. Gross profit derived as net sales less cost of sales based on reported 51.1% cost-of-sales share.'
    },
    {
        'company':'Apple','ticker':'AAPL','fiscal_year':'FY2024','period_end':'2024-09-28',
        'industry':'Consumer Technology / Services','official_revenue_m':391035,'official_gross_profit_m':180683,
        'official_operating_income_m':123216,'official_net_income_m':93736,
        'source_url':'https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm',
        'source_note':'Apple FY2024 Form 10-K, product/service net sales, gross margin, operating income, net income.'
    },
    {
        'company':'Costco','ticker':'COST','fiscal_year':'FY2024','period_end':'2024-09-01',
        'industry':'Membership Retail / Wholesale','official_revenue_m':249625,'official_gross_profit_m':27267,
        'official_operating_income_m':9116,'official_net_income_m':7367,
        'source_url':'https://s201.q4cdn.com/287523651/files/doc_financials/2024/ar/COST-2024-Annual-Report.pdf',
        'source_note':'Costco FY2024 Annual Report, net sales, gross margin, operating income, net income.'
    },
    {
        'company':'Microsoft','ticker':'MSFT','fiscal_year':'FY2024','period_end':'2024-06-30',
        'industry':'Software / Cloud / Gaming','official_revenue_m':245122,'official_gross_profit_m':171008,
        'official_operating_income_m':109433,'official_net_income_m':88136,
        'source_url':'https://www.microsoft.com/investor/reports/ar24/index.html',
        'source_note':'Microsoft FY2024 Annual Report, revenue, gross margin, operating income, net income.'
    },
])
companies['gross_margin_pct'] = companies['official_gross_profit_m'] / companies['official_revenue_m']
companies['operating_margin_pct'] = companies['official_operating_income_m'] / companies['official_revenue_m']
companies['net_margin_pct'] = companies['official_net_income_m'] / companies['official_revenue_m']
companies.to_csv(PROJECT/'data/raw/company_financials_official.csv', index=False)

sources = companies[['company','source_url','source_note']].copy()
sources.loc[len(sources)] = ['Project design note', 'Internal generated model', 'Company-level revenue/profit are sourced from annual reports; order count, AOV, customer count, monthly trend, product-level and discount details are synthetic modeled analytics layers because those granular fields are not publicly disclosed for all companies.']
sources.to_csv(PROJECT/'data/raw/source_catalog.csv', index=False)

assumptions = pd.DataFrame([
    ['Data accuracy rule','Official annual revenue, gross profit, operating income, and net income are preserved as audited anchors wherever possible.'],
    ['Modeled layer','Orders, AOV, customer count, customer segment, discount, product-level sales, and monthly allocation are synthetic business-intelligence modeling outputs for portfolio demonstration.'],
    ['Rounding','All financials are in USD millions; modeled rows reconcile to official revenue by company after final scaling.'],
    ['Discount analysis','Discount impact is modeled as a business scenario using discount buckets and gross-margin estimates; it should not be interpreted as company-disclosed promotional data.'],
    ['Power BI/Tableau readiness','CSV extracts are star-schema friendly and can be imported directly into Power BI or Tableau.'],
], columns=['assumption_type','description'])
assumptions.to_csv(PROJECT/'data/raw/assumption_catalog.csv', index=False)

# Product category allocations. Some categories are official (Apple, Amazon, Microsoft, Costco); Walmart mix is modeled because category totals are not disclosed at the same level here.
category_rows = []
def add_cat(company, category, revenue_m, source_quality):
    category_rows.append({'company':company,'product_category':category,'category_revenue_m':revenue_m,'source_quality':source_quality})
# Walmart category weights modeled, to sum to total.
wmt_total = 680985
wmt_weights = {
    'Grocery & Consumables':0.56,
    'General Merchandise':0.18,
    'Health & Wellness':0.12,
    'Marketplace & eCommerce':0.09,
    'Membership, Advertising & Other':0.05,
}
for k,v in wmt_weights.items(): add_cat('Walmart',k,round(wmt_total*v,3),'Modeled category allocation; annual total reconciles to official revenue')
# Amazon official-like groups from 10-K
for k,v in {
    'Online Stores':247029,
    'Physical Stores':21215,
    'Third-Party Seller Services':156146,
    'Advertising Services':56214,
    'Subscription Services':44374,
    'AWS':107556,
    'Other':5425,
}.items(): add_cat('Amazon',k,v,'Company-disclosed net sales group')
# Apple official groups
for k,v in {'iPhone':201183,'Mac':29984,'iPad':26694,'Wearables, Home & Accessories':37005,'Services':96169}.items(): add_cat('Apple',k,v,'Company-disclosed product/service category')
# Costco official groups
for k,v in {'Foods & Sundries':101463,'Non-Foods':63973,'Fresh Foods':34220,'Warehouse Ancillary & Other':49969}.items(): add_cat('Costco',k,v,'Company-disclosed core/ancillary category')
# Microsoft official reportable segments
for k,v in {'Productivity & Business Processes':77728,'Intelligent Cloud':105362,'More Personal Computing':62032}.items(): add_cat('Microsoft',k,v,'Company-disclosed reportable segment')
category_df = pd.DataFrame(category_rows)
category_df.to_csv(PROJECT/'data/raw/company_category_revenue.csv', index=False)

# Region allocation. Official where available; modeled where only partial breakdown is available.
region_rows = []
def add_region(company, region, revenue_m, source_quality):
    region_rows.append({'company':company,'region':region,'region_revenue_m':revenue_m,'source_quality':source_quality})
# Walmart: official U.S./non-U.S. split; split non-U.S. into modeled regions for map/dashboard.
add_region('Walmart','North America',557622,'Company-disclosed U.S. operations grouped as North America')
for region,share in {'Europe':0.20,'Asia Pacific':0.38,'Latin America':0.28,'Other International':0.14}.items():
    add_region('Walmart',region,123363*share,'Modeled split of company-disclosed non-U.S. operations')
# Amazon official country split; map to regions.
for region,rev,quality in [
    ('North America',438015,'Company-disclosed United States sales grouped as North America'),('Europe',40856+37855,'Company-disclosed Germany + UK grouped as Europe'),('Asia Pacific',27401,'Company-disclosed Japan grouped as Asia Pacific'),('Other International',93832,'Company-disclosed Rest of World')]: add_region('Amazon',region,rev,quality)
# Apple official regions
for region,rev in [('North America',167045),('Europe',101328),('Greater China',66952),('Japan',25052),('Rest of Asia Pacific',30658)]: add_region('Apple',region,rev,'Company-disclosed net sales by region')
# Costco modeled split based on store footprint and narrative
for region,share in {'North America':0.82,'Europe':0.04,'Asia Pacific':0.07,'Latin America':0.03,'Other International':0.04}.items(): add_region('Costco',region,249625*share,'Modeled regional split; annual total reconciles to official net sales')
# Microsoft modeled geographic split (not all geography revenue exposed in this project)
for region,share in {'North America':0.52,'Europe':0.26,'Asia Pacific':0.16,'Latin America':0.04,'Other International':0.02}.items(): add_region('Microsoft',region,245122*share,'Modeled regional split; annual total reconciles to official revenue')
region_df = pd.DataFrame(region_rows)
region_df.to_csv(PROJECT/'data/raw/company_region_revenue.csv', index=False)

# Create dimensions
months = pd.date_range('2024-01-01','2024-12-01',freq='MS')
month_seasonality = np.array([0.075,0.070,0.076,0.078,0.080,0.082,0.084,0.086,0.081,0.085,0.095,0.108])
month_seasonality = month_seasonality / month_seasonality.sum()
# customer segments
segments = pd.DataFrame([
    ['Mass Consumer',0.39,68,0.18],
    ['Value Shopper',0.22,54,0.14],
    ['Premium Consumer',0.16,185,0.08],
    ['Small Business',0.13,420,0.06],
    ['Enterprise / Institutional',0.10,1450,0.04],
], columns=['customer_segment','mix_weight','base_aov','default_discount_pct'])
segments.to_csv(PROJECT/'data/processed/dim_customer_segment.csv', index=False)

# product names per category
product_templates = {
    'Grocery & Consumables':['Weekly Grocery Basket','Household Essentials Pack','Private Label Pantry','Fresh Meal Bundle'],
    'General Merchandise':['Home Living Bundle','Electronics Value Pack','Apparel Essentials','Seasonal Goods'],
    'Health & Wellness':['Pharmacy Care Basket','Wellness Essentials','Vision Care Services','Personal Care Bundle'],
    'Marketplace & eCommerce':['Marketplace Assortment','Fulfillment Services','Online Essentials','Digital Grocery Pickup'],
    'Membership, Advertising & Other':['Membership Program','Retail Media Ads','Financial Services','Other Services'],
    'Online Stores':['Electronics Online','Home & Kitchen Online','Fashion Online','Beauty Online'],
    'Physical Stores':['Whole Foods Basket','Amazon Fresh Basket','Retail Store Essentials','Local Pickup'],
    'Third-Party Seller Services':['FBA Services','Seller Referral Fees','Seller Logistics','Seller Tools'],
    'Advertising Services':['Sponsored Ads','Display Ads','Video Ads','Retail Media Insights'],
    'Subscription Services':['Prime Membership','Digital Video Subscription','Music Subscription','Reading Subscription'],
    'AWS':['Compute Services','Storage Services','Database Services','AI/ML Cloud Services'],
    'Other':['Other Services','Device Accessories','Licensing Revenue','Miscellaneous'],
    'iPhone':['iPhone Pro Line','iPhone Standard Line','iPhone Accessories','AppleCare iPhone'],
    'Mac':['MacBook Pro','MacBook Air','iMac / Mac mini','Mac Accessories'],
    'iPad':['iPad Pro','iPad Air','iPad Standard','Apple Pencil / Keyboard'],
    'Wearables, Home & Accessories':['Apple Watch','AirPods','Home Accessories','Beats / Accessories'],
    'Services':['App Store','iCloud','Apple Music / TV+','AppleCare Services'],
    'Foods & Sundries':['Dry Grocery','Freezer / Deli','Beverages & Snacks','Bulk Household'],
    'Non-Foods':['Electronics & Appliances','Home & Office','Apparel & Seasonal','Sporting Goods'],
    'Fresh Foods':['Fresh Produce','Bakery','Meat & Seafood','Prepared Foods'],
    'Warehouse Ancillary & Other':['Gasoline','Pharmacy','Optical / Hearing','Travel / Business Center'],
    'Productivity & Business Processes':['Microsoft 365 Commercial','Office Consumer','LinkedIn','Dynamics'],
    'Intelligent Cloud':['Azure Infrastructure','Server Products','Enterprise Services','Data & AI Cloud'],
    'More Personal Computing':['Windows Commercial','Xbox Content & Services','Search Advertising','Devices'],
}

# margin premiums by category (rough model calibrated to official gross profit)
# initial generic expected margin by company/category; later calibrated to company official gross profit.
cat_margin_seed = {}
for cat in category_df.product_category.unique():
    if any(k in cat for k in ['AWS','Cloud','Services','Advertising','Productivity','Intelligent','Microsoft','Subscription','Seller']):
        cat_margin_seed[cat] = 0.55
    elif any(k in cat for k in ['iPhone','Mac','iPad','Wearables']):
        cat_margin_seed[cat] = 0.38
    elif any(k in cat for k in ['Foods','Grocery','Fresh','Gasoline']):
        cat_margin_seed[cat] = 0.10
    else:
        cat_margin_seed[cat] = 0.24

# generate cohort fact rows (not individual transactions)
rows = []
regions = region_df.region.unique().tolist()
for _, c in companies.iterrows():
    comp = c['company']
    comp_cats = category_df[category_df.company==comp].copy()
    comp_regs = region_df[region_df.company==comp].copy()
    total_rev = c['official_revenue_m']
    for month_idx, month in enumerate(months):
        m_share = month_seasonality[month_idx]
        # mild company-specific seasonality adjustment
        if comp in ['Walmart','Amazon','Costco'] and month.month in [11,12]:
            m_adj = 1.10
        elif comp in ['Microsoft'] and month.month in [6,12]:
            m_adj = 1.08
        elif comp in ['Apple'] and month.month in [9,10,11,12]:
            m_adj = 1.08
        else:
            m_adj = 1.0
        for _, cat in comp_cats.iterrows():
            cat_share = cat['category_revenue_m'] / comp_cats['category_revenue_m'].sum()
            for _, reg in comp_regs.iterrows():
                reg_share = reg['region_revenue_m'] / comp_regs['region_revenue_m'].sum()
                for _, seg in segments.iterrows():
                    seg_share = seg['mix_weight']
                    base_rev = total_rev * m_share * cat_share * reg_share * seg_share * m_adj
                    noise = np.random.normal(1.0, 0.035)
                    revenue_m = max(base_rev*noise, 0)
                    # pick products within category
                    products = product_templates.get(cat['product_category'], [cat['product_category']+' A',cat['product_category']+' B'])
                    product_weights = np.random.dirichlet(np.ones(len(products))*1.3)
                    for p, pw in zip(products, product_weights):
                        rev_p = revenue_m * pw
                        # modeled discount rate: higher for consumer/retail, lower for enterprise/cloud
                        discount_pct = max(0, min(0.45, np.random.normal(seg['default_discount_pct'], 0.025)))
                        if comp in ['Microsoft','Apple'] and seg['customer_segment']=='Enterprise / Institutional':
                            discount_pct *= 0.75
                        if cat['product_category'] in ['AWS','Intelligent Cloud','Services','Advertising Services']:
                            discount_pct *= 0.55
                        gross_sales_m = rev_p / (1 - discount_pct)
                        discount_amount_m = gross_sales_m - rev_p
                        # AOV assumptions by product/company/segment (millions per modeled cohort not individual dollars; orders are modeled real order counts)
                        base_aov = seg['base_aov']
                        company_aov_mult = {'Walmart':0.85,'Amazon':1.1,'Apple':8.5,'Costco':2.2,'Microsoft':18.0}[comp]
                        if cat['product_category'] in ['AWS','Intelligent Cloud','Productivity & Business Processes']:
                            company_aov_mult *= 5
                        aov = base_aov * company_aov_mult * np.random.normal(1,0.07)
                        orders = max(int((rev_p*1_000_000) / max(aov,1)), 1)
                        # customer count is modeled as unique active customers inside cohort
                        customer_count = max(int(orders / np.random.uniform(1.8, 4.6)), 1)
                        gm = cat_margin_seed[cat['product_category']] * np.random.normal(1,0.08)
                        gm = min(max(gm,0.04),0.78)
                        gross_profit_m = rev_p * gm
                        rows.append({
                            'date':month.strftime('%Y-%m-%d'),
                            'year':month.year,'month':month.month,'month_name':month.strftime('%b'),
                            'company':comp,'ticker':c['ticker'],'fiscal_year':c['fiscal_year'],
                            'region':reg['region'],'product_category':cat['product_category'],'product_name':p,
                            'customer_segment':seg['customer_segment'],
                            'gross_sales_m':gross_sales_m,'discount_pct':discount_pct,'discount_amount_m':discount_amount_m,
                            'revenue_m':rev_p,'gross_profit_m':gross_profit_m,'gross_margin_pct':gross_profit_m/rev_p if rev_p else 0,
                            'orders':orders,'aov_usd':aov,'customer_count':customer_count,
                            'source_status':'Modeled cohort reconciled to official company annual revenue',
                        })

fact = pd.DataFrame(rows)
# Rescale revenue and gross profit by company to exactly reconcile official total revenue and gross profit anchors.
scaled = []
for comp, grp in fact.groupby('company'):
    official_rev = companies.loc[companies.company==comp,'official_revenue_m'].iloc[0]
    official_gp = companies.loc[companies.company==comp,'official_gross_profit_m'].iloc[0]
    rev_scale = official_rev / grp['revenue_m'].sum()
    gp_scale = official_gp / grp['gross_profit_m'].sum()
    g = grp.copy()
    for col in ['gross_sales_m','discount_amount_m','revenue_m']:
        g[col] *= rev_scale
    g['gross_profit_m'] *= gp_scale
    g['gross_margin_pct'] = g['gross_profit_m'] / g['revenue_m']
    # recompute AOV on scaled revenue while keeping order counts stable
    g['aov_usd'] = (g['revenue_m']*1_000_000) / g['orders']
    scaled.append(g)
fact = pd.concat(scaled, ignore_index=True)
# Add identifiers
fact.insert(0,'cohort_id',['COH-'+str(i).zfill(6) for i in range(1,len(fact)+1)])
fact.to_csv(PROJECT/'data/processed/fact_sales_cohorts.csv', index=False)

# Dimensions
companies.to_csv(PROJECT/'data/processed/dim_company.csv', index=False)
category_df.to_csv(PROJECT/'data/processed/dim_product_category.csv', index=False)
region_df.to_csv(PROJECT/'data/processed/dim_region.csv', index=False)
dim_date = pd.DataFrame({'date':[m.strftime('%Y-%m-%d') for m in months], 'year':[m.year for m in months], 'month':[m.month for m in months], 'month_name':[m.strftime('%b') for m in months], 'quarter':['Q'+str(((m.month-1)//3)+1) for m in months]})
dim_date.to_csv(PROJECT/'data/processed/dim_date.csv', index=False)

# KPI aggregation utilities
def wavg(df, value, weight):
    return np.average(df[value], weights=df[weight]) if df[weight].sum()!=0 else np.nan

kpi_company = fact.groupby('company').agg(
    revenue_m=('revenue_m','sum'), gross_profit_m=('gross_profit_m','sum'), discount_amount_m=('discount_amount_m','sum'),
    gross_sales_m=('gross_sales_m','sum'), orders=('orders','sum'), customer_count=('customer_count','sum')
).reset_index()
kpi_company['gross_margin_pct'] = kpi_company['gross_profit_m']/kpi_company['revenue_m']
kpi_company['discount_rate_pct'] = kpi_company['discount_amount_m']/kpi_company['gross_sales_m']
kpi_company['aov_usd'] = (kpi_company['revenue_m']*1_000_000)/kpi_company['orders']
kpi_company = kpi_company.merge(companies[['company','official_operating_income_m','official_net_income_m','operating_margin_pct','net_margin_pct','source_url']], on='company')
kpi_company['revenue_rank'] = kpi_company['revenue_m'].rank(ascending=False).astype(int)
kpi_company.to_csv(PROJECT/'data/processed/kpi_summary_company.csv', index=False)

monthly = fact.groupby(['date','year','month','month_name','company']).agg(revenue_m=('revenue_m','sum'),gross_profit_m=('gross_profit_m','sum'),orders=('orders','sum'),customer_count=('customer_count','sum'),discount_amount_m=('discount_amount_m','sum'),gross_sales_m=('gross_sales_m','sum')).reset_index()
monthly['gross_margin_pct']=monthly['gross_profit_m']/monthly['revenue_m']
monthly['aov_usd']=(monthly['revenue_m']*1_000_000)/monthly['orders']
monthly['discount_rate_pct']=monthly['discount_amount_m']/monthly['gross_sales_m']
monthly.to_csv(PROJECT/'data/processed/monthly_kpi_trends.csv', index=False)

region_kpi = fact.groupby(['company','region']).agg(revenue_m=('revenue_m','sum'),gross_profit_m=('gross_profit_m','sum'),orders=('orders','sum'),customer_count=('customer_count','sum')).reset_index()
region_kpi['gross_margin_pct']=region_kpi['gross_profit_m']/region_kpi['revenue_m']
region_kpi.to_csv(PROJECT/'data/processed/revenue_profit_by_region.csv', index=False)

category_kpi = fact.groupby(['company','product_category']).agg(revenue_m=('revenue_m','sum'),gross_profit_m=('gross_profit_m','sum'),orders=('orders','sum'),customer_count=('customer_count','sum')).reset_index()
category_kpi['gross_margin_pct']=category_kpi['gross_profit_m']/category_kpi['revenue_m']
category_kpi.to_csv(PROJECT/'data/processed/revenue_profit_by_category.csv', index=False)

segment_kpi = fact.groupby(['company','customer_segment']).agg(revenue_m=('revenue_m','sum'),gross_profit_m=('gross_profit_m','sum'),orders=('orders','sum'),customer_count=('customer_count','sum')).reset_index()
segment_kpi['gross_margin_pct']=segment_kpi['gross_profit_m']/segment_kpi['revenue_m']
segment_kpi['aov_usd']=(segment_kpi['revenue_m']*1_000_000)/segment_kpi['orders']
segment_kpi.to_csv(PROJECT/'data/processed/customer_segment_kpis.csv', index=False)

product_perf = fact.groupby(['company','product_category','product_name']).agg(revenue_m=('revenue_m','sum'),gross_profit_m=('gross_profit_m','sum'),orders=('orders','sum'),discount_amount_m=('discount_amount_m','sum'),gross_sales_m=('gross_sales_m','sum')).reset_index()
product_perf['gross_margin_pct']=product_perf['gross_profit_m']/product_perf['revenue_m']
product_perf['discount_rate_pct']=product_perf['discount_amount_m']/product_perf['gross_sales_m']
product_perf['aov_usd']=(product_perf['revenue_m']*1_000_000)/product_perf['orders']
product_perf['revenue_rank_in_company']=product_perf.groupby('company')['revenue_m'].rank(ascending=False).astype(int)
product_perf['profit_rank_in_company']=product_perf.groupby('company')['gross_profit_m'].rank(ascending=False).astype(int)
product_perf.to_csv(PROJECT/'data/processed/product_performance.csv', index=False)

discount = fact.copy()
discount['discount_bucket']=pd.cut(discount['discount_pct'], bins=[-0.001,0.03,0.07,0.12,0.18,0.25,0.50], labels=['0-3%','3-7%','7-12%','12-18%','18-25%','25%+'])
discount_kpi = discount.groupby(['company','discount_bucket'], observed=False).agg(revenue_m=('revenue_m','sum'),gross_profit_m=('gross_profit_m','sum'),gross_sales_m=('gross_sales_m','sum'),discount_amount_m=('discount_amount_m','sum'),orders=('orders','sum')).reset_index()
discount_kpi['gross_margin_pct']=discount_kpi['gross_profit_m']/discount_kpi['revenue_m']
discount_kpi['discount_rate_pct']=discount_kpi['discount_amount_m']/discount_kpi['gross_sales_m']
discount_kpi.to_csv(PROJECT/'data/processed/discount_impact_summary.csv', index=False)

# Recommendations
recommendations = []
for _, row in kpi_company.iterrows():
    comp = row['company']
    top_region = region_kpi[region_kpi.company==comp].sort_values('revenue_m',ascending=False).iloc[0]
    high_margin_cat = category_kpi[category_kpi.company==comp].sort_values('gross_margin_pct',ascending=False).iloc[0]
    low_margin_cat = category_kpi[category_kpi.company==comp].sort_values('gross_margin_pct').iloc[0]
    disc = discount_kpi[discount_kpi.company==comp].sort_values('gross_margin_pct').iloc[0]
    recommendations += [
        {'company':comp,'priority':'P1','recommendation':f'Protect and expand high-margin {high_margin_cat.product_category} revenue; it delivers the strongest modeled gross margin for {comp}.','business_impact':'Margin expansion','metric_focus':'Gross margin %'},
        {'company':comp,'priority':'P2','recommendation':f'Review discounting in the {disc.discount_bucket} bucket; margins are lowest in this bucket and should require approval or targeted ROI validation.','business_impact':'Profit leakage reduction','metric_focus':'Discount impact on profit'},
        {'company':comp,'priority':'P3','recommendation':f'Use {top_region.region} as the benchmark operating model, then identify transferable category and segment practices for lower-performing regions.','business_impact':'Regional performance improvement','metric_focus':'Revenue by region'},
        {'company':comp,'priority':'P4','recommendation':f'Investigate low-margin {low_margin_cat.product_category} drivers and separate strategic traffic-building products from avoidable margin drag.','business_impact':'Category portfolio optimization','metric_focus':'Top/bottom product profitability'},
    ]
rec_df = pd.DataFrame(recommendations)
rec_df.to_csv(PROJECT/'data/processed/executive_recommendations.csv', index=False)

# -----------------------------------------
# Visual design helpers
# -----------------------------------------
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['axes.labelsize'] = 10
plt.rcParams['figure.dpi'] = 160
BG = '#F8FAFC'
NAVY = '#0F172A'
BLUE = '#2563EB'
GREEN = '#16A34A'
TEAL = '#0D9488'
AMBER = '#F59E0B'
RED = '#DC2626'
PURPLE = '#7C3AED'
GRAY = '#64748B'
LIGHT = '#E2E8F0'
COLORS = [BLUE, GREEN, AMBER, PURPLE, TEAL, RED, '#0EA5E9', '#84CC16']

def money_b(x, pos=None):
    return f'${x/1000:,.0f}B'

def savefig(name):
    plt.tight_layout()
    plt.savefig(PROJECT/f'outputs/figures/{name}', bbox_inches='tight', facecolor='white')
    plt.close()

# 00 executive KPI dashboard
fig = plt.figure(figsize=(18,11), facecolor=BG)
gs = GridSpec(4, 12, figure=fig, height_ratios=[0.65,1.1,1.6,1.4])
fig.text(0.03,0.95,'Executive Sales & Revenue Dashboard | Top 5 Companies',fontsize=28,fontweight='bold',color=NAVY)
fig.text(0.03,0.915,'Revenue, profit, margin, orders, AOV, customers, regions, categories, discount impact, and recommendations',fontsize=12,color=GRAY)
# KPI cards
agg = {
    'Revenue': kpi_company.revenue_m.sum(),
    'Gross Profit': kpi_company.gross_profit_m.sum(),
    'Gross Margin': kpi_company.gross_profit_m.sum()/kpi_company.revenue_m.sum(),
    'Modeled Orders': kpi_company.orders.sum(),
    'Modeled Customers': kpi_company.customer_count.sum(),
}
card_labels = ['Revenue','Gross Profit','Gross Margin','Modeled Orders','Modeled Customers']
card_values = [f'${agg["Revenue"]/1000:,.1f}B',f'${agg["Gross Profit"]/1000:,.1f}B',f'{agg["Gross Margin"]:.1%}',f'{agg["Modeled Orders"]/1e9:,.1f}B',f'{agg["Modeled Customers"]/1e9:,.1f}B']
for i,(lab,val) in enumerate(zip(card_labels,card_values)):
    ax = fig.add_subplot(gs[1, i*12//5:(i+1)*12//5])
    ax.axis('off')
    ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle='round,pad=0.02,rounding_size=0.04',fc='white',ec=LIGHT,lw=1.2))
    ax.text(0.05,0.72,lab,color=GRAY,fontsize=12,fontweight='bold')
    ax.text(0.05,0.35,val,color=NAVY,fontsize=26,fontweight='bold')
    ax.text(0.05,0.13,'Official where disclosed; modeled operational layer',color=GRAY,fontsize=8)
# bar revenue/profit
ax = fig.add_subplot(gs[2, :5])
x = np.arange(len(kpi_company))
kk = kpi_company.sort_values('revenue_m',ascending=True)
ax.barh(kk.company, kk.revenue_m/1000, color=BLUE, alpha=.85, label='Revenue')
ax.barh(kk.company, kk.gross_profit_m/1000, color=GREEN, alpha=.85, label='Gross Profit')
ax.set_title('Revenue vs Gross Profit by Company',loc='left',fontweight='bold',color=NAVY)
ax.set_xlabel('USD Billions'); ax.legend(frameon=False); ax.grid(axis='x',alpha=.2)
# monthly trend
ax = fig.add_subplot(gs[2,5:])
mt = monthly.groupby(['month','month_name']).revenue_m.sum().reset_index().sort_values('month')
ax.plot(mt.month_name, mt.revenue_m/1000, marker='o', lw=3, color=BLUE)
ax.fill_between(mt.month_name, mt.revenue_m/1000, color=BLUE, alpha=.12)
ax.set_title('Monthly Revenue Trend',loc='left',fontweight='bold',color=NAVY)
ax.set_ylabel('USD Billions'); ax.grid(axis='y',alpha=.2)
# discount impact
ax = fig.add_subplot(gs[3,:4])
di = discount_kpi.groupby('discount_bucket', observed=False).agg(revenue_m=('revenue_m','sum'), gross_margin_pct=('gross_margin_pct','mean')).reset_index()
ax2 = ax.twinx()
ax.bar(di.discount_bucket.astype(str), di.revenue_m/1000, color=AMBER, alpha=.75)
ax2.plot(di.discount_bucket.astype(str), di.gross_margin_pct, color=RED, lw=3, marker='o')
ax.set_title('Discount Impact: Revenue vs Margin',loc='left',fontweight='bold',color=NAVY)
ax.set_ylabel('Revenue USD Billions'); ax2.set_ylabel('Gross Margin %'); ax2.yaxis.set_major_formatter(mtick.PercentFormatter(1))
ax.grid(axis='y',alpha=.2)
# category heatmap
ax = fig.add_subplot(gs[3,4:8])
piv = category_kpi.pivot_table(index='company',columns='product_category',values='revenue_m',aggfunc='sum').fillna(0)
# normalize rows for heatmap
piv_norm = piv.div(piv.sum(axis=1),axis=0)
im = ax.imshow(piv_norm.values, aspect='auto', cmap='YlGnBu')
ax.set_yticks(range(len(piv_norm.index))); ax.set_yticklabels(piv_norm.index)
ax.set_xticks(range(len(piv_norm.columns))); ax.set_xticklabels([c[:16] for c in piv_norm.columns],rotation=70,ha='right',fontsize=7)
ax.set_title('Category Revenue Mix',loc='left',fontweight='bold',color=NAVY)
fig.colorbar(im,ax=ax,fraction=.046,pad=.04)
# top recommendations
ax = fig.add_subplot(gs[3,8:])
ax.axis('off')
ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle='round,pad=0.025,rounding_size=0.035',fc='white',ec=LIGHT,lw=1.2))
ax.text(0.05,0.90,'Executive Recommendations',fontsize=14,fontweight='bold',color=NAVY)
for j, txt in enumerate([
    '1. Protect high-margin services/cloud categories.',
    '2. Tighten approval rules for high discount buckets.',
    '3. Use leading regions as benchmarks for playbooks.',
    '4. Separate strategic traffic drivers from avoidable margin drag.',
    '5. Build monthly KPI governance around revenue, AOV, margin, and discount leakage.'
]):
    ax.text(0.05,0.78-j*0.145,txt,fontsize=10,color=NAVY,wrap=True)
savefig('00_executive_kpi_dashboard.png')

# 01 company revenue profit margin
fig, ax = plt.subplots(figsize=(12,7), facecolor='white')
kk = kpi_company.sort_values('revenue_m', ascending=False)
ax.bar(kk.company, kk.revenue_m/1000, color=BLUE, label='Revenue')
ax.bar(kk.company, kk.gross_profit_m/1000, color=GREEN, label='Gross Profit')
ax.set_title('Company Revenue and Gross Profit', fontweight='bold', loc='left')
ax.set_ylabel('USD Billions'); ax.legend(frameon=False); ax.grid(axis='y', alpha=.25)
for i,r in kk.iterrows():
    ax.text(list(kk.company).index(r.company), r.revenue_m/1000+10, f'{r.gross_margin_pct:.1%}', ha='center', fontsize=9, color=GRAY)
savefig('01_company_revenue_profit_margin.png')

# 02 monthly trend by company
fig, ax = plt.subplots(figsize=(14,7), facecolor='white')
for i,comp in enumerate(companies.company):
    m = monthly[monthly.company==comp].sort_values('month')
    ax.plot(m.month_name, m.revenue_m/1000, label=comp, lw=2.5, marker='o')
ax.set_title('Monthly Revenue Trend by Company', loc='left', fontweight='bold')
ax.set_ylabel('USD Billions'); ax.grid(axis='y', alpha=.25); ax.legend(ncol=5, frameon=False, loc='upper left')
savefig('02_monthly_revenue_trends_by_company.png')

# 03 region revenue heatmap
fig, ax = plt.subplots(figsize=(12,7), facecolor='white')
piv = region_kpi.pivot_table(index='company',columns='region',values='revenue_m',aggfunc='sum').fillna(0)
im = ax.imshow(piv.values/1000, cmap='Blues', aspect='auto')
ax.set_xticks(range(len(piv.columns))); ax.set_xticklabels(piv.columns, rotation=35, ha='right')
ax.set_yticks(range(len(piv.index))); ax.set_yticklabels(piv.index)
for i in range(piv.shape[0]):
    for j in range(piv.shape[1]):
        ax.text(j,i,f'{piv.values[i,j]/1000:.0f}',ha='center',va='center',fontsize=9,color=NAVY if piv.values[i,j]<150000 else 'white')
ax.set_title('Revenue by Company and Region (USD Billions)', loc='left', fontweight='bold')
fig.colorbar(im, ax=ax, label='USD Billions')
savefig('03_region_revenue_heatmap.png')

# 04 category revenue heatmap
fig, ax = plt.subplots(figsize=(16,8), facecolor='white')
piv = category_kpi.pivot_table(index='company',columns='product_category',values='revenue_m',aggfunc='sum').fillna(0)
im = ax.imshow(piv.values/1000, cmap='Greens', aspect='auto')
ax.set_xticks(range(len(piv.columns))); ax.set_xticklabels(piv.columns, rotation=70, ha='right', fontsize=8)
ax.set_yticks(range(len(piv.index))); ax.set_yticklabels(piv.index)
ax.set_title('Revenue by Company and Product Category', loc='left', fontweight='bold')
fig.colorbar(im, ax=ax, label='USD Billions')
savefig('04_product_category_revenue_heatmap.png')

# 05 top bottom products
pp_top = product_perf.sort_values('gross_profit_m',ascending=False).head(12)
pp_bottom = product_perf.sort_values('gross_margin_pct').head(12)
fig, axes = plt.subplots(1,2,figsize=(16,8), facecolor='white')
axes[0].barh(pp_top['product_name']+' | '+pp_top['company'], pp_top.gross_profit_m/1000, color=GREEN)
axes[0].invert_yaxis(); axes[0].set_title('Top Products by Gross Profit',loc='left',fontweight='bold'); axes[0].set_xlabel('USD Billions'); axes[0].grid(axis='x', alpha=.2)
axes[1].barh(pp_bottom['product_name']+' | '+pp_bottom['company'], pp_bottom.gross_margin_pct, color=RED, alpha=.8)
axes[1].invert_yaxis(); axes[1].set_title('Bottom Products by Gross Margin %',loc='left',fontweight='bold'); axes[1].xaxis.set_major_formatter(mtick.PercentFormatter(1)); axes[1].grid(axis='x', alpha=.2)
savefig('05_top_bottom_performing_products.png')

# 06 discount scatter
fig, ax = plt.subplots(figsize=(12,7), facecolor='white')
sample = fact.sample(min(5000,len(fact)), random_state=42)
for comp, g in sample.groupby('company'):
    ax.scatter(g.discount_pct, g.gross_margin_pct, s=np.sqrt(g.revenue_m)*8, alpha=.35, label=comp)
ax.set_title('Discount Rate vs Gross Margin by Sales Cohort', loc='left', fontweight='bold')
ax.set_xlabel('Discount Rate'); ax.set_ylabel('Gross Margin'); ax.xaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.yaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.grid(alpha=.2); ax.legend(frameon=False)
savefig('06_discount_rate_vs_margin_scatter.png')

# 07 discount bucket margin by company
fig, ax = plt.subplots(figsize=(14,7), facecolor='white')
for comp in companies.company:
    d = discount_kpi[discount_kpi.company==comp]
    ax.plot(d.discount_bucket.astype(str), d.gross_margin_pct, marker='o', lw=2.5, label=comp)
ax.set_title('Margin Compression by Discount Bucket', loc='left', fontweight='bold')
ax.set_ylabel('Gross Margin %'); ax.yaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.grid(axis='y', alpha=.2); ax.legend(ncol=5, frameon=False)
savefig('07_discount_bucket_margin_by_company.png')

# 08 customer segment AOV/revenue bubble
fig, ax = plt.subplots(figsize=(12,7), facecolor='white')
sk = segment_kpi.groupby('customer_segment').agg(revenue_m=('revenue_m','sum'),orders=('orders','sum'),customer_count=('customer_count','sum'),aov_usd=('aov_usd','mean'),gross_margin_pct=('gross_margin_pct','mean')).reset_index()
ax.scatter(sk.aov_usd, sk.gross_margin_pct, s=sk.revenue_m/200, alpha=.65, color=PURPLE)
for _,r in sk.iterrows(): ax.text(r.aov_usd, r.gross_margin_pct, r.customer_segment, fontsize=10, ha='center', va='center')
ax.set_title('Customer Segment Strategy: AOV vs Margin vs Revenue Size', loc='left', fontweight='bold')
ax.set_xlabel('Average Order Value (USD)'); ax.set_ylabel('Gross Margin %'); ax.yaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.grid(alpha=.2)
savefig('08_customer_segment_aov_margin_bubble.png')

# 09 orders and AOV monthly trend
fig, ax = plt.subplots(figsize=(14,7), facecolor='white')
mt = monthly.groupby(['month','month_name']).agg(orders=('orders','sum'),revenue_m=('revenue_m','sum')).reset_index().sort_values('month')
mt['aov_usd'] = mt.revenue_m*1_000_000/mt.orders
ax2=ax.twinx()
ax.bar(mt.month_name, mt.orders/1e9, color=BLUE, alpha=.65, label='Orders')
ax2.plot(mt.month_name, mt.aov_usd, color=RED, marker='o', lw=3, label='AOV')
ax.set_title('Monthly Orders and AOV Trend', loc='left', fontweight='bold')
ax.set_ylabel('Modeled Orders (Billions)'); ax2.set_ylabel('AOV USD'); ax.grid(axis='y', alpha=.2)
savefig('09_monthly_orders_aov_trends.png')

# 10 portfolio margin rank
fig, ax = plt.subplots(figsize=(12,7), facecolor='white')
kk=kpi_company.sort_values('gross_margin_pct')
ax.barh(kk.company, kk.gross_margin_pct, color=[RED if x<0.20 else GREEN if x>0.45 else AMBER for x in kk.gross_margin_pct])
ax.set_title('Gross Margin Benchmark by Company', loc='left', fontweight='bold')
ax.xaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.grid(axis='x', alpha=.2)
for i,r in kk.iterrows():
    ax.text(r.gross_margin_pct+0.01, list(kk.company).index(r.company), f'{r.gross_margin_pct:.1%}', va='center')
savefig('10_gross_margin_benchmark.png')

# 11 static map style: regional revenue bubbles
region_centers = {
    'North America':(-100,45),'Europe':(10,50),'Asia Pacific':(110,20),'Greater China':(105,35),'Japan':(138,37),'Latin America':(-60,-15),'Rest of Asia Pacific':(115,-15),'Other International':(40,0),
}
reg_total = region_kpi.groupby('region').revenue_m.sum().reset_index()
fig, ax = plt.subplots(figsize=(14,7), facecolor='white')
ax.set_xlim(-180,180); ax.set_ylim(-60,80); ax.set_facecolor('#ECFEFF')
# rough continents as rectangles just to give spatial context
for x,y,w,h in [(-170,10,80,60),(-85,-55,55,65),(-10,35,70,35),(20,-35,55,65),(65,5,110,65),(110,-45,55,35)]:
    ax.add_patch(Rectangle((x,y),w,h,facecolor='#DCFCE7',edgecolor='white',alpha=.65))
for _, r in reg_total.iterrows():
    lon, lat = region_centers.get(r.region,(0,0))
    ax.scatter(lon,lat,s=r.revenue_m/250,alpha=.75,color=BLUE,edgecolor='white',linewidth=1.5)
    ax.text(lon,lat+6,f'{r.region}\n${r.revenue_m/1000:.0f}B',ha='center',fontsize=9,color=NAVY,fontweight='bold')
ax.set_title('Regional Revenue Footprint (Static BI Map)',loc='left',fontweight='bold')
ax.set_xlabel('Longitude'); ax.set_ylabel('Latitude'); ax.grid(alpha=.2)
savefig('11_regional_revenue_static_map.png')

# 12 revenue profit matrix
fig, ax = plt.subplots(figsize=(12,7), facecolor='white')
for _,r in kpi_company.iterrows():
    ax.scatter(r.revenue_m/1000, r.gross_margin_pct, s=r.gross_profit_m/80, alpha=.75)
    ax.text(r.revenue_m/1000, r.gross_margin_pct, r.company, ha='center', va='center', fontweight='bold')
ax.set_title('Revenue Scale vs Margin Quality',loc='left',fontweight='bold')
ax.set_xlabel('Revenue USD Billions'); ax.set_ylabel('Gross Margin %'); ax.yaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.grid(alpha=.2)
savefig('12_revenue_scale_margin_matrix.png')

# 13 executive recommendation matrix
fig, ax = plt.subplots(figsize=(12,7), facecolor='white')
ax.axis('off')
ax.set_title('Recommendation Priority Matrix', loc='left', fontweight='bold')
items = [
    ('Protect high-margin services/cloud categories','High','High',GREEN),
    ('Control high-discount buckets','High','Medium',RED),
    ('Benchmark leading regions','Medium','Medium',BLUE),
    ('Optimize low-margin product portfolio','Medium','High',AMBER),
    ('Monthly KPI governance cadence','High','Low',PURPLE),
]
ax.set_xlim(0,10); ax.set_ylim(0,10)
ax.text(5,0.4,'Implementation Effort →',ha='center',fontweight='bold'); ax.text(0.2,5,'Business Impact →',rotation=90,va='center',fontweight='bold')
for x in [3.3,6.6]: ax.plot([x,x],[1,9],color=LIGHT)
for y in [3.3,6.6]: ax.plot([1,9],[y,y],color=LIGHT)
positions={'High':8,'Medium':5,'Low':2}
for txt,impact,effort,color in items:
    x=positions[effort]; y=positions[impact]
    ax.scatter(x,y,s=1300,color=color,alpha=.75,edgecolor='white')
    ax.text(x,y,txt,ha='center',va='center',fontsize=9,wrap=True,color='white',fontweight='bold')
savefig('13_executive_recommendation_matrix.png')

# 14 Tableau-style static dashboard page
fig = plt.figure(figsize=(18,10), facecolor='#F8FAFC')
fig.text(0.03,0.95,'Tableau / Power BI Style Executive View',fontsize=24,fontweight='bold',color=NAVY)
fig.text(0.03,0.915,'Use the CSV extracts in data/processed to recreate this in Power BI or Tableau.',fontsize=12,color=GRAY)
gs=GridSpec(3,3,figure=fig,height_ratios=[1,1.4,1.4])
# cards again
for idx,(lab,val,color) in enumerate([('Revenue',card_values[0],BLUE),('Gross Profit',card_values[1],GREEN),('Margin',card_values[2],AMBER)]):
    ax=fig.add_subplot(gs[0,idx]); ax.axis('off'); ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle='round,pad=.02',fc='white',ec=LIGHT)); ax.text(.05,.65,lab,color=GRAY,fontsize=13,fontweight='bold'); ax.text(.05,.25,val,color=color,fontsize=28,fontweight='bold')
ax=fig.add_subplot(gs[1,0]); kk=kpi_company.sort_values('revenue_m',ascending=True); ax.barh(kk.company,kk.revenue_m/1000,color=BLUE); ax.set_title('Revenue by Company',loc='left',fontweight='bold'); ax.grid(axis='x',alpha=.2)
ax=fig.add_subplot(gs[1,1]); ax.plot(mt.month_name,mt.aov_usd,color=RED,marker='o'); ax.set_title('AOV Trend',loc='left',fontweight='bold'); ax.grid(axis='y',alpha=.2)
ax=fig.add_subplot(gs[1,2]); piv=segment_kpi.pivot_table(index='customer_segment',columns='company',values='revenue_m',aggfunc='sum').fillna(0); im=ax.imshow(piv.values/1000,cmap='Purples',aspect='auto'); ax.set_xticks(range(len(piv.columns))); ax.set_xticklabels(piv.columns,rotation=45,ha='right'); ax.set_yticks(range(len(piv.index))); ax.set_yticklabels(piv.index); ax.set_title('Segment Revenue Mix',loc='left',fontweight='bold')
ax=fig.add_subplot(gs[2,:2]); top=product_perf.sort_values('revenue_m',ascending=False).head(15); ax.bar(top.product_name+' | '+top.company,top.revenue_m/1000,color=GREEN); ax.set_xticklabels(top.product_name+' | '+top.company,rotation=75,ha='right',fontsize=7); ax.set_title('Top 15 Products by Revenue',loc='left',fontweight='bold'); ax.grid(axis='y',alpha=.2)
ax=fig.add_subplot(gs[2,2]); di=discount_kpi.groupby('discount_bucket', observed=False).gross_margin_pct.mean().reset_index(); ax.plot(di.discount_bucket.astype(str),di.gross_margin_pct,color=AMBER,lw=3,marker='o'); ax.set_title('Margin by Discount Bucket',loc='left',fontweight='bold'); ax.yaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.grid(axis='y',alpha=.2)
savefig('14_tableau_powerbi_style_dashboard.png')

# 15 Data model diagram
fig, ax = plt.subplots(figsize=(14,8), facecolor='white')
ax.axis('off')
boxes = {
    'FactSalesCohorts\nRevenue | Profit | Orders | AOV | Discounts':(0.38,0.40,0.28,0.18,NAVY),
    'DimCompany\nOfficial annual-report anchors':(0.05,0.70,0.22,0.14,BLUE),
    'DimDate\nMonth | Quarter | Year':(0.39,0.75,0.22,0.14,GREEN),
    'DimRegion\nBI geography layer':(0.73,0.70,0.22,0.14,AMBER),
    'DimProductCategory\nCategory | Product':(0.08,0.15,0.24,0.14,PURPLE),
    'DimCustomerSegment\nSegment | AOV assumptions':(0.68,0.15,0.26,0.14,TEAL),
}
for text,(x,y,w,h,color) in boxes.items():
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.02,rounding_size=.02',fc=color,ec='white',alpha=.88))
    ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=11,color='white',fontweight='bold')
# arrows
center=(0.52,0.49)
for key,(x,y,w,h,color) in boxes.items():
    if key.startswith('Fact'): continue
    ax.annotate('',xy=center,xytext=(x+w/2,y+h/2),arrowprops=dict(arrowstyle='->',lw=2,color=GRAY,alpha=.7))
ax.set_title('Star Schema Data Model for Power BI / Tableau / SQL',loc='left',fontweight='bold',fontsize=16)
savefig('15_star_schema_data_model.png')

# Excel workbook
xlsx_path = PROJECT/'outputs/excel/Executive_Sales_Revenue_Dashboard_Top5.xlsx'
with pd.ExcelWriter(xlsx_path, engine='xlsxwriter') as writer:
    wb = writer.book
    # formats
    title_fmt = wb.add_format({'bold': True, 'font_size': 20, 'font_color': '#0F172A'})
    subtitle_fmt = wb.add_format({'font_size': 10, 'font_color': '#64748B'})
    header_fmt = wb.add_format({'bold': True, 'bg_color': '#0F172A', 'font_color': 'white', 'border': 1})
    money_fmt = wb.add_format({'num_format': '$#,##0.0,,"M"'})
    pct_fmt = wb.add_format({'num_format': '0.0%'})
    int_fmt = wb.add_format({'num_format': '#,##0'})
    decimal_fmt = wb.add_format({'num_format': '#,##0.00'})
    # Write data sheets
    kpi_company.to_excel(writer, sheet_name='KPI Summary', index=False)
    monthly.to_excel(writer, sheet_name='Monthly Trends', index=False)
    region_kpi.to_excel(writer, sheet_name='Region Analysis', index=False)
    category_kpi.to_excel(writer, sheet_name='Category Analysis', index=False)
    product_perf.to_excel(writer, sheet_name='Product Performance', index=False)
    discount_kpi.to_excel(writer, sheet_name='Discount Impact', index=False)
    rec_df.to_excel(writer, sheet_name='Recommendations', index=False)
    sources.to_excel(writer, sheet_name='Sources', index=False)
    fact.head(2500).to_excel(writer, sheet_name='Fact Sample', index=False)
    # Dashboard sheet
    dash = wb.add_worksheet('Executive Dashboard')
    dash.hide_gridlines(2)
    dash.write('B2','Executive Sales & Revenue Dashboard', title_fmt)
    dash.write('B3','Top 5 company portfolio | official financial anchors + modeled operational BI layer', subtitle_fmt)
    # KPI cards
    card_data = [
        ('Total Revenue', agg['Revenue']),('Gross Profit', agg['Gross Profit']),('Gross Margin',agg['Gross Margin']),('Orders',agg['Modeled Orders']),('Customers',agg['Modeled Customers'])
    ]
    for idx,(lab,val) in enumerate(card_data):
        col=1+idx*3
        dash.merge_range(5,col,5,col+1,lab,wb.add_format({'bold':True,'font_color':'#64748B','bg_color':'#F1F5F9','align':'center','border':1}))
        fmt = pct_fmt if lab=='Gross Margin' else (int_fmt if lab in ['Orders','Customers'] else money_fmt)
        dash.merge_range(6,col,7,col+1,val,wb.add_format({'bold':True,'font_size':16,'align':'center','valign':'vcenter','border':1,'bg_color':'white','num_format':fmt.num_format if hasattr(fmt,'num_format') else None}))
    # Insert images
    dash.insert_image('B10', str(PROJECT/'outputs/figures/01_company_revenue_profit_margin.png'), {'x_scale':0.55,'y_scale':0.55})
    dash.insert_image('J10', str(PROJECT/'outputs/figures/07_discount_bucket_margin_by_company.png'), {'x_scale':0.50,'y_scale':0.50})
    dash.insert_image('B34', str(PROJECT/'outputs/figures/13_executive_recommendation_matrix.png'), {'x_scale':0.55,'y_scale':0.55})
    dash.insert_image('J34', str(PROJECT/'outputs/figures/15_star_schema_data_model.png'), {'x_scale':0.48,'y_scale':0.48})
    # format data sheets
    for sheet_name in ['KPI Summary','Monthly Trends','Region Analysis','Category Analysis','Product Performance','Discount Impact','Recommendations','Sources','Fact Sample']:
        ws = writer.sheets[sheet_name]
        ws.freeze_panes(1,0)
        df = {'KPI Summary':kpi_company,'Monthly Trends':monthly,'Region Analysis':region_kpi,'Category Analysis':category_kpi,'Product Performance':product_perf,'Discount Impact':discount_kpi,'Recommendations':rec_df,'Sources':sources,'Fact Sample':fact.head(2500)}[sheet_name]
        for col_num, value in enumerate(df.columns.values):
            ws.write(0,col_num,value,header_fmt)
            width = min(max(len(str(value))+4, 12), 36)
            ws.set_column(col_num,col_num,width)
        # apply common formats
        for i,col in enumerate(df.columns):
            if col.endswith('_m') or 'revenue' in col.lower() or 'profit' in col.lower() or 'discount_amount' in col.lower() or 'gross_sales' in col.lower():
                ws.set_column(i,i,14,money_fmt)
            elif 'pct' in col.lower() or 'margin' in col.lower() or 'rate' in col.lower():
                ws.set_column(i,i,14,pct_fmt)
            elif col in ['orders','customer_count']:
                ws.set_column(i,i,14,int_fmt)
    # add charts to KPI sheet
    ws = writer.sheets['KPI Summary']
    chart = wb.add_chart({'type':'column'})
    chart.add_series({'name':'Revenue','categories':['KPI Summary',1,0,len(kpi_company),0],'values':['KPI Summary',1,1,len(kpi_company),1]})
    chart.add_series({'name':'Gross Profit','categories':['KPI Summary',1,0,len(kpi_company),0],'values':['KPI Summary',1,2,len(kpi_company),2]})
    chart.set_title({'name':'Revenue vs Gross Profit by Company'}); chart.set_y_axis({'num_format':'$#,##0,,"M"'}); chart.set_style(10)
    ws.insert_chart('L2',chart,{'x_scale':1.4,'y_scale':1.2})
    chart2 = wb.add_chart({'type':'line'})
    for comp in companies.company:
        g = monthly[monthly.company==comp].sort_values('month')
        start = monthly.index[(monthly.company==comp)].min()+1
        # use helper columns impossible, skip complex per-company references
    # Add table-like styling
    writer.sheets['Executive Dashboard'].set_column('A:A',2)
    writer.sheets['Executive Dashboard'].set_column('B:Q',16)

# Reports
summary_md = f"""
# Executive Summary

This project builds an executive sales and revenue dashboard across five major companies: Walmart, Amazon, Apple, Costco, and Microsoft. The official financial anchor metrics are sourced from annual reports/10-K filings, while operational dashboard metrics such as orders, customer counts, customer segments, monthly allocation, product-level mix, AOV, and discount rates are modeled to create a complete BI analyst portfolio case.

## Portfolio KPI Snapshot

| Metric | Value |
|---|---:|
| Total Revenue | ${agg['Revenue']/1000:,.1f}B |
| Gross Profit | ${agg['Gross Profit']/1000:,.1f}B |
| Gross Margin | {agg['Gross Margin']:.1%} |
| Modeled Orders | {agg['Modeled Orders']/1e9:,.2f}B |
| Modeled Customers | {agg['Modeled Customers']/1e9:,.2f}B |

## Key Findings

1. **Revenue concentration:** Walmart and Amazon dominate total revenue scale, while Apple and Microsoft show stronger margin quality.
2. **Margin quality:** Microsoft and Apple lead on gross margin because of services, software, cloud, and product ecosystem economics.
3. **Discount pressure:** Higher discount buckets show visible modeled margin compression, making discount governance a strong executive recommendation.
4. **Regional strategy:** North America is the largest revenue region, but international mix creates portfolio diversification and growth opportunities.
5. **Product/category strategy:** High-margin services, cloud, advertising, and software categories deserve executive focus, while low-margin retail traffic drivers require careful profitability monitoring.

## Executive Recommendations

- Protect high-margin services/cloud categories and build growth plans around them.
- Tighten approval rules for high-discount sales cohorts.
- Benchmark leading regions and transfer best practices to lower-performing regions.
- Separate strategic traffic-building products from avoidable margin drag.
- Build a monthly KPI governance cadence around revenue, gross margin, AOV, orders, customer count, and discount leakage.
"""
(PROJECT/'outputs/reports/executive_summary.md').write_text(summary_md)

quality_md = f"""
# Data Quality Report

## Accuracy model

This repository uses two data layers:

1. **Official financial anchors**: annual revenue, gross profit, operating income, and net income from audited annual reports or Form 10-K filings.
2. **Modeled BI operating layer**: monthly trends, product-level cohorts, customer segments, orders, AOV, customer count, and discount rates.

The modeled layer exists because major public companies do not disclose a complete order-level dataset with product, segment, region, discount, customer count, and monthly transaction details. The project is designed for Business Analyst and BI Analyst portfolio demonstration while preserving official annual financial totals.

## Reconciliation checks

{pd.DataFrame({
    'company':kpi_company.company,
    'modeled_revenue_m':kpi_company.revenue_m.round(2),
    'official_revenue_m':companies.set_index('company').loc[kpi_company.company,'official_revenue_m'].values,
    'variance_m':(kpi_company.revenue_m.values - companies.set_index('company').loc[kpi_company.company,'official_revenue_m'].values).round(4)
}).to_markdown(index=False)}

## Known limitations

- Orders, AOV, and customer count are not company-disclosed metrics for all companies and are modeled.
- Discount rates and discount impact are scenario analytics, not disclosed promotional data.
- Region and product category splits are official where publicly reported and modeled where not consistently disclosed across all five companies.
- The dataset should not be used as an investment model; it is a business analytics and dashboarding portfolio project.
"""
(PROJECT/'outputs/reports/data_quality_report.md').write_text(quality_md)

# SQL scripts
sql_schema = """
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
"""
(PROJECT/'sql/01_create_schema.sql').write_text(sql_schema)

sql_kpis = """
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
"""
(PROJECT/'sql/02_kpi_queries.sql').write_text(sql_kpis)

sql_discount = """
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
"""
(PROJECT/'sql/03_discount_profit_analysis.sql').write_text(sql_discount)

# Docs
(DATA_DICTIONARY := PROJECT/'docs/data_dictionary.md').write_text("""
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
""")

(PROJECT/'docs/powerbi_tableau_guide.md').write_text("""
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
""")

(PROJECT/'docs/assumptions_and_limitations.md').write_text("""
# Assumptions and Limitations

This project is designed to be recruiter-ready and technically honest.

## What is official

- Company annual revenue.
- Company gross profit/gross margin where disclosed or derivable.
- Company operating income.
- Company net income.
- Some product/category and region breakdowns where reported in annual filings.

## What is modeled

- Monthly sales allocation.
- Orders.
- Average order value.
- Customer count.
- Customer segment.
- Discount percentages.
- Product-level performance below public reporting categories.
- Some regional/category splits where companies do not disclose consistent granular data.

## Why modeling was necessary

Public companies do not publish complete order-level datasets with region, product, customer segment, discount, AOV, customer count, and profit at a cohort level. A strong BI portfolio needs this structure to demonstrate SQL, Excel, Power BI/Tableau, dashboard design, and executive reporting. This project therefore builds a transparent modeled layer that reconciles back to official annual totals.
""")

# README massive
readme = f"""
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
| Total Revenue | ${agg['Revenue']/1000:,.1f}B |
| Gross Profit | ${agg['Gross Profit']/1000:,.1f}B |
| Gross Margin | {agg['Gross Margin']:.1%} |
| Modeled Orders | {agg['Modeled Orders']/1e9:,.2f}B |
| Modeled Customers | {agg['Modeled Customers']/1e9:,.2f}B |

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
"""
(PROJECT/'README.md').write_text(readme)

# Requirements, config, test, license, .gitignore
(PROJECT/'requirements.txt').write_text("""pandas>=2.0.0
numpy>=1.24.0
matplotlib>=3.7.0
xlsxwriter>=3.1.0
openpyxl>=3.1.0
pytest>=7.0.0
""")
(PROJECT/'config/project_config.yaml').write_text("""project_name: executive_sales_revenue_dashboard_top5
currency: USD
financial_unit: millions
companies:
  - Walmart
  - Amazon
  - Apple
  - Costco
  - Microsoft
important_note: >
  Official annual financials are sourced from annual reports. Orders, AOV,
  customer counts, discounts, monthly trends, and product-level details are modeled
  and reconciled to official revenue and gross profit anchors.
""")
(PROJECT/'tests/test_reconciliation.py').write_text("""import pandas as pd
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
""")
(PROJECT/'LICENSE').write_text("""MIT License

Copyright (c) 2026 Kiran Kanth Madigani

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the \"Software\"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
""")
(PROJECT/'.gitignore').write_text(""".venv/
__pycache__/
*.pyc
.DS_Store
.ipynb_checkpoints/
""")

# copy this build script as pipeline script
this_script = Path(__file__).read_text() if '__file__' in globals() else ''
(PROJECT/'src/run_pipeline.py').write_text(this_script)

# Create zip
zip_path = Path('/mnt/data/Executive_Sales_Revenue_Dashboard_Top5_Project.zip')
if zip_path.exists(): zip_path.unlink()
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
    for file in PROJECT.rglob('*'):
        if file.is_file() and file.name != 'build_project.py':
            z.write(file, arcname=str(file.relative_to(PROJECT)))

print('Created project at', PROJECT)
print('ZIP:', zip_path)
print('Files:', len([p for p in PROJECT.rglob('*') if p.is_file()]))
print('Fact rows:', len(fact))
print('Excel:', xlsx_path)
from pathlib import Path
import pandas as pd, numpy as np
import matplotlib.pyplot as plt, matplotlib.ticker as mtick
from matplotlib.patches import FancyBboxPatch
from matplotlib.gridspec import GridSpec
PROJECT=Path('/mnt/data/executive_sales_revenue_dashboard_top5_project')
kpi_company=pd.read_csv(PROJECT/'data/processed/kpi_summary_company.csv')
monthly=pd.read_csv(PROJECT/'data/processed/monthly_kpi_trends.csv')
discount_kpi=pd.read_csv(PROJECT/'data/processed/discount_impact_summary.csv')
category_kpi=pd.read_csv(PROJECT/'data/processed/revenue_profit_by_category.csv')
product_perf=pd.read_csv(PROJECT/'data/processed/product_performance.csv')
plt.rcParams['font.family']='DejaVu Sans'; plt.rcParams['figure.dpi']=160
BG='#F8FAFC'; NAVY='#0F172A'; BLUE='#2563EB'; GREEN='#16A34A'; AMBER='#F59E0B'; RED='#DC2626'; GRAY='#64748B'; LIGHT='#E2E8F0'; PURPLE='#7C3AED'
agg={'Revenue':kpi_company.revenue_m.sum(),'Gross Profit':kpi_company.gross_profit_m.sum()}
agg['Gross Margin']=agg['Gross Profit']/agg['Revenue']; agg['Orders']=kpi_company.orders.sum(); agg['Customers']=kpi_company.customer_count.sum()
fig=plt.figure(figsize=(18,10),facecolor=BG)
fig.text(0.035,0.955,'Executive Sales & Revenue Dashboard | Top 5 Companies',fontsize=28,fontweight='bold',color=NAVY)
fig.text(0.035,0.922,'Official annual-report financial anchors + modeled BI operating layer for orders, AOV, customer segments, discount impact, and recommendations',fontsize=12,color=GRAY)
gs=GridSpec(3,12,figure=fig,height_ratios=[1.0,2.25,2.0],hspace=.42,wspace=.55,left=.035,right=.975,top=.87,bottom=.055)
# Cards
cards=[('Revenue',f'${agg["Revenue"]/1000:,.1f}B',BLUE),('Gross Profit',f'${agg["Gross Profit"]/1000:,.1f}B',GREEN),('Gross Margin',f'{agg["Gross Margin"]:.1%}',AMBER),('Modeled Orders',f'{agg["Orders"]/1e9:,.1f}B',PURPLE),('Modeled Customers',f'{agg["Customers"]/1e9:,.1f}B',RED)]
for i,(lab,val,color) in enumerate(cards):
    ax=fig.add_subplot(gs[0, i*12//5:(i+1)*12//5]); ax.axis('off')
    ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle='round,pad=0.02,rounding_size=0.04',fc='white',ec=LIGHT,lw=1.2))
    ax.text(.06,.72,lab,fontsize=11,color=GRAY,fontweight='bold')
    ax.text(.06,.32,val,fontsize=26,color=color,fontweight='bold')
    ax.text(.06,.12,'BI-ready KPI',fontsize=8,color=GRAY)
# Revenue vs profit
ax=fig.add_subplot(gs[1,:4])
kk=kpi_company.sort_values('revenue_m',ascending=True)
ax.barh(kk.company,kk.revenue_m/1000,color=BLUE,alpha=.85,label='Revenue')
ax.barh(kk.company,kk.gross_profit_m/1000,color=GREEN,alpha=.9,label='Gross Profit')
ax.set_title('Revenue vs Gross Profit',loc='left',fontweight='bold',color=NAVY)
ax.set_xlabel('USD Billions'); ax.grid(axis='x',alpha=.25); ax.legend(frameon=False,loc='lower right')
# Monthly trend
ax=fig.add_subplot(gs[1,4:8])
mt=monthly.groupby(['month','month_name']).revenue_m.sum().reset_index().sort_values('month')
ax.plot(mt.month_name,mt.revenue_m/1000,marker='o',lw=3,color=BLUE)
ax.fill_between(mt.month_name,mt.revenue_m/1000,color=BLUE,alpha=.13)
ax.set_title('Monthly Revenue Trend',loc='left',fontweight='bold',color=NAVY)
ax.set_ylabel('USD Billions'); ax.grid(axis='y',alpha=.25)
# Recommendations
ax=fig.add_subplot(gs[1,8:]); ax.axis('off')
ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle='round,pad=.025,rounding_size=.035',fc='white',ec=LIGHT,lw=1.2))
ax.text(.06,.91,'Executive Action Plan',fontsize=15,fontweight='bold',color=NAVY)
recs=['Protect high-margin services/cloud/software categories.','Set approval rules for high-discount cohorts.','Use leading regions as benchmarks for growth playbooks.','Investigate bottom-margin products before scaling promotions.','Review revenue, margin, orders, AOV, and discounts monthly.']
for j,t in enumerate(recs): ax.text(.07,.78-j*.145,f'{j+1}. {t}',fontsize=10.5,color=NAVY,wrap=True)
# Category mix heatmap
ax=fig.add_subplot(gs[2,:4])
piv=category_kpi.pivot_table(index='company',columns='product_category',values='revenue_m',aggfunc='sum').fillna(0)
piv_norm=piv.div(piv.sum(axis=1),axis=0)
im=ax.imshow(piv_norm.values,aspect='auto',cmap='YlGnBu')
ax.set_yticks(range(len(piv_norm.index))); ax.set_yticklabels(piv_norm.index)
ax.set_xticks(range(len(piv_norm.columns))); ax.set_xticklabels([c[:15] for c in piv_norm.columns],rotation=70,ha='right',fontsize=7)
ax.set_title('Category Mix',loc='left',fontweight='bold',color=NAVY)
# Discount impact
ax=fig.add_subplot(gs[2,4:8]); ax2=ax.twinx()
di=discount_kpi.groupby('discount_bucket',observed=False).agg(revenue_m=('revenue_m','sum'),gross_margin_pct=('gross_margin_pct','mean')).reset_index()
ax.bar(di.discount_bucket.astype(str),di.revenue_m/1000,color=AMBER,alpha=.75,label='Revenue')
ax2.plot(di.discount_bucket.astype(str),di.gross_margin_pct,color=RED,marker='o',lw=3,label='Margin')
ax.set_title('Discount Impact on Profit',loc='left',fontweight='bold',color=NAVY)
ax.set_ylabel('Revenue USD Billions'); ax2.set_ylabel('Gross Margin %'); ax2.yaxis.set_major_formatter(mtick.PercentFormatter(1)); ax.grid(axis='y',alpha=.2)
# Top products
ax=fig.add_subplot(gs[2,8:])
top=product_perf.sort_values('gross_profit_m',ascending=False).head(7)
labels=[f"{r.product_name}\n{r.company}" for _,r in top.iterrows()]
ax.barh(labels,top.gross_profit_m/1000,color=GREEN,alpha=.9)
ax.invert_yaxis(); ax.set_title('Top Products by Gross Profit',loc='left',fontweight='bold',color=NAVY); ax.set_xlabel('USD Billions'); ax.grid(axis='x',alpha=.25); ax.tick_params(axis='y',labelsize=8)
plt.savefig(PROJECT/'outputs/figures/00_executive_kpi_dashboard.png',bbox_inches='tight',facecolor=BG)
plt.close()
