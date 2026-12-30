# Procurement Intelligence | Five-year data and SQL package

The reporting window is **January 2021 to December 2025**. All data and company names are fictional. The source tables also include a small set of boundary events so December/January does not artificially reset open orders. The report-ready views use the stated analysis window where appropriate; the receipt export retains boundary events for drill-through. Use the calendar to filter the receipt fact to 2021–2025.

## Start here

- **Open `csv/supplier_rankings.csv`** and filter `period_id` to `2025-12` for the final three-month rankings. Rank 1 means highest attention on that measure, not best supplier. There is no composite score.
- **Open `procurement.sqlite`** in a SQLite client to inspect the original rows and analytical views. No database server is needed for this package.
- **For Power BI:** use the CSVs as sources. The suggested starting model is in `DATA_DICTIONARY.md`; a Power BI report file is not included in this delivery.
- **Rebuild:** run `python generate.py` (or `py generate.py` on Windows) from this folder. It writes a new database and CSVs under `rebuilt/`. Use `--output another-folder` for additional builds. Only the Python standard library is used. The default seed is fixed.
- **Verify:** run `python verify.py` for the delivered database (or pass `rebuilt/procurement.sqlite` to check a rebuilt one). Run `python query_plan.py` to repeat the index comparison. The checked output is in `VALIDATION.txt` and `QUERY_PLAN.txt`.

## What is being measured

1. **Delivery:** A line is on time in full when cumulative received quantity reaches ordered quantity by the promise date. The original-due-month cohort is fixed for both promise-date views. A revised promise after month close is excluded from the revised denominator for that snapshot. Revisions and receipts dated on or after the next month are ignored for that month; receipts use event date rather than a separate recording timestamp. The original promise is the ranking metric.
2. **Contract exposure:** Match the price in effect on the order date. Flag missing or overlapping records and exclude them from the matched price benchmark. The price ranking uses **positive ordered price variance ÷ matched contract benchmark** (it is not an invoice or payment measure). A signed variance is also provided.
3. **Spend:** Received quantity × PO unit price, by receipt month. This is a proxy, not invoiced spend. The bridge splits change into price, volume, mix, new-in-period, and absent-in-period items. Compare only compatible units within a category, and separate items present in just one period. The bridge compares both previous months and the same month a year earlier.
4. **Rankings:** Use three full months and rank delivery (lower is worse), above-contract ratio (higher is worse), and received spend (higher is more exposure) separately. Delivery requires at least 20 due lines. Price requires at least 20 matched lines and at least 80% contract-match coverage. These thresholds are case-study assumptions. Ties share a rank. The deterioration field compares the last three months with the previous three when both have enough observations.

The supplier patterns were intentionally generated to test the analysis. Treat them as fictional case-study findings, not empirical claims about real vendors. The SQL was tested in SQLite; it has not been ported to SQL Server or validated in Power BI.
