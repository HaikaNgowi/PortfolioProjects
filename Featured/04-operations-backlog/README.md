# Operations & Backlog

**Business question:** Which planned starts and unfinished installations need attention, what drives settled-lot cost variance, and where would a regional supplier change save money?

A fictional dataset of 2,195 lots supports three Power BI reporting pages. The planned-lot backlog is a current snapshot and is separate from started lots with unfinished installations. Posted cost and purchasing estimates are compared on a settled-lot basis.

- 110 planned lots; 522 scheduled unfinished items, and 44 without a schedule.
- 2025 posted cost exceeded estimate by $320,793.68 for modeled scopes.
- FL-102: switching Clear Glen only in favorable regions models $7,904.69 savings, compared with $4,416.92 from switching all three regions.

These are simulated costs/savings, not employer results or realized savings.

## Technical evidence
- [Schema](data_and_model/schema.sql), [reporting views](data_and_model/reporting.sql), [pricing logic](data_and_model/pricing.sql)
- [Decision queries](data_and_model/example_queries.sql), including regional RFQ scenario comparison
- [Setup, relationships and date definitions](data_and_model/START_HERE.md)
- [Validation](data_and_model/PRICING_VALIDATION.txt)
- [Backlog](screenshots/01_Backlog_and_Install_Readiness.png), [costs](screenshots/02_Settled_Lot_Costs.png), [RFQ](screenshots/03_Supplier_Pricing_and_RFQ_Scenarios.png)

Open the included SQLite database in a SQLite client and run the decision queries. Power BI screenshots show the reporting layer; the editable report is not bundled.

## Final Power BI implementation
[Power BI implementation](powerbi/README.md) · [DAX expressions](powerbi/business_dax.dax) · [Report visual bindings](powerbi/visual_bindings.md). Documented from the final editable report, with local source paths removed.

## Full implementation and reproducibility

- [Source table definitions](data_and_model/schema.sql) and [complete reporting SQL](data_and_model/reporting.sql) implement the planned, started and settled fact grains.
- [Supplier awards, contract prices and regional RFQ SQL](data_and_model/pricing.sql) retain the complete effective-date and quote-selection decisions; [example decision queries](data_and_model/example_queries.sql) trace the results.
- Regenerate the fictional dataset with [generate_and_validate.py](data_and_model/generate_and_validate.py), then add pricing with [add_and_validate_pricing.py](data_and_model/add_and_validate_pricing.py), in a scratch copy as directed in the setup guide.
- [Implementation and metric walkthrough](IMPLEMENTATION.md); [report checks](data_and_model/REPORT_CHECKS.txt); [RFQ checks](data_and_model/PRICE_REPORT_CHECKS.txt).
- [Full Power Query imports](powerbi/power_query/), [DAX](powerbi/business_dax.dax), and [visual bindings](powerbi/visual_bindings.md) document the final reporting layer.
