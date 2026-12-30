# Operations & Backlog | Power BI starter

**Version 2. Synthetic data only.** This ZIP supersedes the original Power BI starter. It keeps the backlog and settled-cost data and adds supplier price history, regional quotes, and a 90-day price forecast. This package is ready to import into Power BI Desktop. It contains three complete settlement years (2023–2025), 2026 settlements through December 16, and a current view of active and planned lots at that cutoff. It does not contain historical backlog snapshots, and the current backlog should not be trended as though it does.

**2,195 fictional lots across 18 communities, 9 markets, and 3 regions.** The three categories are Flooring, Cabinets, and Countertops, including seven SKUs, standard and upgraded options, and main level, upper level, kitchen, and bath work areas.

## Your first step
1. Extract the ZIP into your portfolio folder. Keep the `powerbi_csv` folder there so the Power BI paths stay stable.
2. Open **a new** Power BI Desktop report. Save it as **Operations & Backlog.pbix** beside this guide. Leave Procurement Intelligence as-is.
3. Select **Home → Get data → Text/CSV**. Open `powerbi_csv/dim_lot.csv` and select **Load**. That is the list of lots and locations. Check for **2,195 rows** in Table view. If you want to work one step at a time, stop here.
4. To continue independently, import the five remaining CSVs from `powerbi_csv` the same way. Do not use the hardwood prototype CSVs or the SQLite database as a Power BI source.

[Microsoft Power BI Desktop data sources](https://learn.microsoft.com/en-us/power-bi/connect-data/desktop-data-sources)

## Connect the tables
In Model view verify the eight relationships below. Use active **one-to-many, single direction** from the left-hand table to each fact on the right. If automatic detection connects the facts directly, remove only those extra relationship lines. Check that date columns are Date, identifiers are Text, and spend fields are Fixed decimal number.

- `dim_lot[lot_id]` → `fact_planned_demand[lot_id]`, `fact_install_readiness[lot_id]`, `fact_settled_cost[lot_id]`, and `fact_price_scenarios[lot_id]`.
- `dim_scope[scope_key]` → the `scope_key` in those same four tables.

Use the dimension tables for region, state, market, market type, community, phase, and category filters. Use `fact_install_readiness[schedule_week]` for the installation heatmap and `fact_settled_cost[settlement_year]` for the cost-page year slicer. The 2026 settlement year is partial. Don't add rows across date bases or combine the open and settled cost totals.

[Microsoft guide to Power BI relationships](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-create-and-manage-relationships)

## What the three pages should answer

**1. Backlog & Install Readiness.** Show non-started lots and their planned estimate separately from scheduled open installation work. Use a matrix with market down the side and schedule week across the top, colored by the count of unfinished jobs that lack enough material. Keep undated work in a separate scheduling card or table. The lot-detail table should show scheduled date, part, area, delivery quantity, installed quantity, and remaining quantity. Because units differ by part, sum dollars or work-item counts, not mixed quantities. Material ready means recorded material available for that work item covers the uninstalled quantity; it is not a crew availability claim.

**2. Settled Lot Costs.** Use a phase waterfall for posted minus estimated spend; pair it with phase/category and lot evidence. Positive variance means above estimate. Filter Material, Labor, or Other, and keep Unallocated visible when reporting the total. This is spend for the modeled scopes only, not the total cost of building the whole house. The waterfall should use variance as its value and phase on the category axis.

**3. Price & RFQ Scenarios.** Compare current terms, incumbent price changes, and full or selective supplier switches on the same forecast volume. Start with SKU FL-102. See `PRICE_AND_RFQ.md` for the page layout, measures, and verified totals.

## Suggested starter measures
Use these with the loaded tables. Format money as Currency and the four counts as Whole number.

```dax
Planned Lots = DISTINCTCOUNT(fact_planned_demand[lot_id])
Planned Estimate = SUM(fact_planned_demand[planned_estimate])
Scheduled Open Items = CALCULATE(COUNTROWS(fact_install_readiness), NOT ISBLANK(fact_install_readiness[scheduled_date]))
Needs Scheduling = CALCULATE(COUNTROWS(fact_install_readiness), fact_install_readiness[due_status] = "Needs scheduling")
Scheduled Material Gaps = CALCULATE([Scheduled Open Items], fact_install_readiness[material_status] IN {"Waiting on material", "Partially supplied"})
Settled Lots = DISTINCTCOUNT(fact_settled_cost[lot_id])
Estimated Spend = SUM(fact_settled_cost[estimated_spend])
Posted Spend = SUM(fact_settled_cost[posted_spend])
Cost Variance = [Posted Spend] - [Estimated Spend]
```

Paste measures one at a time, replacing the full default formula. Before formatting, check the unfiltered report against `REPORT_CHECKS.txt`.

## Why the numbers tie
- Planned demand is one current estimate line per not-started lot/option/area. Started estimates live separately. No fake snapshot history.
- Delivery and installation rows are first totaled independently at work-ID level, using events through the report date. SQL only joins the totals back to the work item, so split events cannot multiply costs. Work with no schedule stays visible instead of showing up as overdue.
- The settled-cost view stacks estimated and posted costs with `UNION ALL` and totals each at lot/phase/category/component level. That preserves credits, unallocated ledger costs, and buckets with no matching line without multiplying estimates.
- The priority rank orders scheduled items first, by date and then remaining estimated cost. It is a fixed starting sort, not a ranking recalculated by Power BI filters.

`operations_backlog.sqlite` contains the fictional source tables (including options and raw event/ledger details). You do not need it to start Power BI. `schema.sql`, `reporting.sql`, and `generate_and_validate.py` reproduce the database and report exports. To rebuild version 2, run `python generate_and_validate.py` and then `python add_and_validate_pricing.py`. Do this in a scratch copy; it replaces the demo SQLite file and CSV exports in its own folder. `VALIDATION.txt` and `PRICING_VALIDATION.txt` list the checks already run. The .pbix is yours to create; it is not included.
