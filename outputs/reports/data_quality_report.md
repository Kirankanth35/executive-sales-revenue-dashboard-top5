
# Data Quality Report

## Accuracy model

This repository uses two data layers:

1. **Official financial anchors**: annual revenue, gross profit, operating income, and net income from audited annual reports or Form 10-K filings.
2. **Modeled BI operating layer**: monthly trends, product-level cohorts, customer segments, orders, AOV, customer count, and discount rates.

The modeled layer exists because major public companies do not disclose a complete order-level dataset with product, segment, region, discount, customer count, and monthly transaction details. The project is designed for Business Analyst and BI Analyst portfolio demonstration while preserving official annual financial totals.

## Reconciliation checks

| company   |   modeled_revenue_m |   official_revenue_m |   variance_m |
|:----------|--------------------:|---------------------:|-------------:|
| Amazon    |              637959 |               637959 |            0 |
| Apple     |              391035 |               391035 |            0 |
| Costco    |              249625 |               249625 |            0 |
| Microsoft |              245122 |               245122 |           -0 |
| Walmart   |              680985 |               680985 |            0 |

## Known limitations

- Orders, AOV, and customer count are not company-disclosed metrics for all companies and are modeled.
- Discount rates and discount impact are scenario analytics, not disclosed promotional data.
- Region and product category splits are official where publicly reported and modeled where not consistently disclosed across all five companies.
- The dataset should not be used as an investment model; it is a business analytics and dashboarding portfolio project.
