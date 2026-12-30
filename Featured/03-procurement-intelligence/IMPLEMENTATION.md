# Implementation: procurement intelligence

The original complete SQL is in [02_analytics.sql](02_analytics.sql). The database and CSV exports serve as a reproducible analytical layer, with the final report expressions in [powerbi/](powerbi/README.md). The modeled case deliberately keeps distinct business date bases and grains independent so joins cannot multiply spend.

## Query map

| View or script | Grain | Key business rule |
|---|---|---|
| receipt_spend | Receipt event | Received quantity × PO unit cents is a purchasing spend proxy, not invoiced actuals. |
| delivery_line_month | Order line in its original promised-date month | Use due cohort for denominator; use ROW_NUMBER for last recorded revision before close; use cumulative SUM over receipt order to find first complete date. Split receipts cannot count as multiple due lines. |
| contract_check | Purchase order line | Effective-date join using a half-open validity range. Exactly one match only; missing and overlapping rows receive explicit status and no benchmark variance. |
| spend_bridge | Comparison periods × category × unit of measure | Comparable item price, volume and mix are separate from new/exiting items; aggregate prior and current receipt dollars and quantities first. |
| supplier_monthly_scorecard | Period × supplier | Cross-join complete calendar and supplier dimensions, then left-join independent receipt, delivery and price facts. Keep zero observations and undefined denominator rates distinct. |
| supplier_trailing_metrics | Period × supplier, rolling 3-month metrics | Window over a complete supplier-month calendar. Compute weighted rates from sums, not average monthly percentages. Three observed rows are required before ranking. |
| supplier_rankings | Period × supplier | DENSE_RANK separately for delivery, pricing and exposure. Review thresholds require 20 eligible lines; pricing additionally requires 80% coverage. These thresholds are modeled assumptions. |
| receipt_fact | Receipt event | Join item and order details while retaining receipt grain. |
| contract_fact | PO line | Add PO dates and dimension keys to contract matching status. |

## Representative tests and decisions
Run [04_portfolio_queries.sql](04_portfolio_queries.sql) against the provided database to inspect supplier rankings, PO-line price evidence, receipt totals and the spend bridge. Rebuild from [01_schema.sql](01_schema.sql), [02_analytics.sql](02_analytics.sql), [03_indexes.sql](03_indexes.sql) and [generate.py](generate.py) in a scratch directory. [verify.py](verify.py) validates historical cutoffs, receipt splits, overlaps and missing contracts, rank eligibility, complete dates, exports and spend reconciliation. [query_plan.py](query_plan.py) demonstrates query-plan improvement for one selected access path with and without indexes; timing is not a universal performance claim.

## Different dates answer different questions

- Received spend uses receipt date. Pricing exposure uses PO order date, effective price window and ordered quantity.
- Delivery uses the original promised month; later-revised promises are audited but cannot retrospectively remove a line from the original cohort. Unfulfilled or late orders remain in the due-line denominator.
- All supplier dimensions filter their own facts; a direct fact-to-fact join at different grains would multiply rows. Final reporting filters and measures are documented in [DAX and visual bindings](powerbi/README.md).
- Positive above-contract amounts support an investigation. Below-contract lines are retained in signed variance but do not offset positive exposure; the measure is not invoiced overpayment.

The independent 3-month review selects December 2025 (October–December); the full historical dataset spans 60 months from 2021 to 2025. The dashboard is designed to preserve this distinction. See [validation details](VALIDATION.txt), [data dictionary](DATA_DICTIONARY.md) and the final [case study](docs/CASE_STUDY.md).
