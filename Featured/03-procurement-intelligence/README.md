# Procurement Intelligence

**Which suppliers should procurement investigate first, and which purchase-order lines explain why?** This project uses SQLite and Power BI to separate delivery risk, above-contract pricing, and spend exposure. The dataset spans **2021–2025**, with **25,946 fictional purchase-order lines** and **12 suppliers**. All data and names are synthetic. No employer data or realized savings are represented.

[Read the case study](docs/CASE_STUDY.md) · [Explore the sample SQL](04_portfolio_queries.sql) · [See the data dictionary](DATA_DICTIONARY.md)

## December 2025 review

- **Alder Reach Supply** had the largest rolling three-month received spend ($992,485 rounded), but only **79 of 188** due lines arrived on time and in full (**42.0%**). A delivery review should start with late and incomplete lines.
- **Cedar Span Components** had strong delivery performance (**91.0%**), but positive PO price differences were **$26,180.58** in Q4 (**12.4%** of the matched contract benchmark). Panels grade 3 was the largest item contributor at **$2,663.12**. Review the price and contract dates on those PO lines; this does not measure invoiced overpayments.

![Supplier Priorities with December 2025 selected, showing four KPIs, the supplier rankings, category spend, and two trend charts.](images/supplier-priorities.png)

## Reproduce the SQL analysis

Python 3 with SQLite window-function support is sufficient; the scripts use the standard library only. Run these commands from this folder:

```bash
python verify.py
python generate.py --output rebuilt
python verify.py rebuilt/procurement.sqlite
python query_plan.py
```

The first command checks the bundled database and CSVs. The next two regenerate and check a separate copy. The generator won’t overwrite an existing database, so choose a new output folder each time. On Windows, use `py` if that’s your Python command. Open `procurement.sqlite` in a SQLite client and run the examples in [04_portfolio_queries.sql](04_portfolio_queries.sql) one at a time.

## Model and validation

- **SQL:** Running receipt totals identify when order lines reached full quantity. Contract prices are matched as of the PO date using effective date ranges; missing or overlapping matches are flagged. Rolling scorecards rank supplier delivery, price exposure, and received spend separately, with eligibility thresholds for low-volume or low-coverage groups. A separate spend bridge reconciles price, volume, mix, and new or exiting items.
- **Power BI:** The overview period picker updates the rolling cards, ranks, and spend donut. Long-history charts remain independent. Supplier Detail uses a shared supplier lookup and keeps delivery and pricing facts separate, with order-level evidence. Delivery uses original due date, pricing uses PO order date, and spend uses receipt date. The overall delivery rate is weighted by due lines.
- **Validation:** [35 passing checks](VALIDATION.txt) cover the 60-month reporting window, split receipts, missing or overlapping prices, low-volume ranks, the spend bridge, exports, and source regeneration. [The query plan](QUERY_PLAN.txt) records a reproducible SQLite index comparison. The reported timing applies to that one query and test environment.

| Path | What to open |
|---|---|
| `01_schema.sql`, `02_analytics.sql`, `03_indexes.sql` | Source tables, analytical views, and indexes |
| `04_portfolio_queries.sql` | Examples for priorities, contract pricing, spend, and the spend bridge |
| `procurement.sqlite`, `csv/` | Ready-to-query database and exports |
| `generate.py`, `verify.py`, `query_plan.py` | Repeatable generation, validation, and query-plan check |
| `docs/`, `images/` | Case study, original data-package notes, and Power BI captures |

The Power BI report is shown in screenshots. The editable `.pbix` is not bundled, and no live report link is required to review the analysis.

## Final Power BI implementation
[Power BI implementation](powerbi/README.md) · [DAX expressions](powerbi/business_dax.dax) · [Report visual bindings](powerbi/visual_bindings.md). Documented from the final editable report, with local source paths removed.

## Full SQL, report expressions and query walkthrough

The four SQL files contain the complete implementation rather than dashboard-only examples:
- [Source schema](01_schema.sql), [analytical views](02_analytics.sql), [indexes](03_indexes.sql), [decision queries](04_portfolio_queries.sql).
- [Data generation](generate.py), [validation code](verify.py) and [query-plan comparison](query_plan.py).
- [Query and business-grain walkthrough](IMPLEMENTATION.md), [data dictionary](DATA_DICTIONARY.md) and [data package](docs/DATA_PACKAGE.md).
- [All native Power Query imports](powerbi/power_query/), [DAX expressions](powerbi/business_dax.dax), and [exact visual bindings](powerbi/visual_bindings.md) from the final model.
