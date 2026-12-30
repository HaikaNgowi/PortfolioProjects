# Start here | Procurement Intelligence

## 1. Keep the project together

Download and extract the ZIP into a location you can keep, for example:
`Documents\Portfolio\Procurement_Intelligence`. Keep the project folder intact so the scripts can find the files beside them.

```text
Procurement_Intelligence_2021-2025/
  START_HERE.md             This guide
  README.md                 Business rules and rerun commands
  DATA_DICTIONARY.md        What each table and output means
  procurement.sqlite        Ready-to-query five-year database
  01_schema.sql             Source table definitions
  02_analytics.sql          Delivery, price, spend and ranking views
  03_indexes.sql            Indexes for the query paths
  04_portfolio_queries.sql  Examples to read or run
  generate.py              Rebuild the fictional data
  verify.py                Check the data and results
  query_plan.py            Compare one query before and after indexing
  VALIDATION.txt           Saved checks from this delivery
  QUERY_PLAN.txt           Saved index comparison
  csv/                     Source tables and Power BI-ready outputs
```

## 2. See the story first (optional, no SQL)

Open `csv/supplier_rankings.csv`, filter `period_id` to `2025-12`, and sort each ranking independently. Alder Reach is #1 by spend; Cedar Span is #1 for the above-contract price ratio. Larkspur has only four due lines in that three-month window, so it has no delivery rank. Alder's original-promise OTIF declined from 83.0% in the three months ending December 2023 to 40.8% in the three months ending March 2024.

## 3. Build the first Power BI page

1. Use Power BI Desktop's [Text/CSV connector](https://learn.microsoft.com/en-us/power-query/connectors/text-csv) to open `csv/supplier_rankings.csv` first. Preview it in Power Query. Keep supplier IDs as text, ranking columns as whole numbers, and rates/ratios as decimal numbers. Keep blank rankings blank.
2. Create a **Supplier Priorities** page with a month filter and a table for supplier, delivery rank, price rank, spend rank, and due-line count. Use the three rank columns separately. Format `otif_3m_rate` and `above_contract_3m_ratio` as percentages. That first page is for portfolio evidence, not for averaging across months.
3. Add `supplier.csv`, `item.csv`, `calendar_day.csv` and the detailed facts `receipt_fact.csv`, `delivery_line_month.csv`, and `contract_fact.csv`. Use separate receipt, original-due, and order date roles where they are useful; keep the facts separate. Use `DATA_DICTIONARY.md` for the relationships. Add trend and supplier detail views after the first page ties out.
4. Verify a control total before adding more visuals: June 2025 received spend across all suppliers is **$1,002,780.97**. Compute receipt spend as the sum of `spend_cents` divided by 100. Use receipt date for this check. Review December 2025 rankings against the CSV, not a visual sort alone.
5. Save the future report to a new `power-bi/` subfolder once built. The ZIP does not contain a Power BI report yet. Python and SQLite are optional for follow-along: the CSVs are already made.

## 4. Optional: inspect the technical work

Open the SQLite database in a SQLite client and run `04_portfolio_queries.sql` one query at a time. The SQL definitions and validation files are included for reproducibility. Save any report screenshots or case-study notes to a separate `case-study/` folder later; there is no need to create it now.
