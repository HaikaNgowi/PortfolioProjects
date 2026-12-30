# Warranty Operations & Spend Analytics

**Business question:** How can warranty spend analysis focus investigation on the right issues, while a structured resolution workflow makes supplier coordination and case ownership visible?

## One case, two complementary contributions

I developed warranty reporting in Power BI to identify spend patterns by phase, item, geography and home volume. I also designed and configured much of the Jira routing within the existing call-center workflow, working with warranty, operations, suppliers, accounting and IT. Approval versus direct supplier routing, return and shipment tracking, the defective/non-defective outcome and cost/payment handling were central to the workflow design. Operational ownership was shared. The workflow is described generically; no internal Jira configuration is copied. These two activities support a common business purpose but are not claimed to be an automated live integration.

## Illustrative analytical demonstration

![Warranty spend dashboard recreation, using fictional records](outputs/warranty_dashboard.png)

The dashboard recreation preserves the original presentation structure using independently generated fictional settlements and warranty claims. It is a static, reproducible analytical illustration, not the original Power BI report or a live connection to Jira. All amounts below are sample results only.

- 3,223 settled homes across 20 sample markets and 3,407 fictional claims.
- $3,434,349.07 spend, or $1,065.58 per settled home; $1,877,187.24 associated with the 2025 settlement cohort.
- HVAC ($847,485.53), plumbing ($667,519.19), and exterior finish ($433,315.38) account for 56.7% of sample spend.
- Air handlers are the largest item driver ($369,119.59). The appropriate next action is to examine specific claim records and validate root causes before escalating to suppliers.
- Material represents 49.2% of spend; labor represents 50.8%. These are examples from the fictional data, not company statistics.

The cohort measure includes claims within 90 days after each home's settlement; the denominator includes all settled homes, even those with no claims. It is not the same as spend posted during each calendar month. All totals reconcile to the fictional claim-level rows.

## Existing operating process

![Generalized spend-to-resolution and feedback flow](outputs/warranty_workflow.svg)

The analytical review informs prioritization; Jira supports the individual request lifecycle. The established workflow accommodates cases requiring approval and direct supplier requests, shipment/return tracking, review of the result and cost/payment handling when required. Use resolved case evidence to inform future reviews; faster turnaround or reduced cost is not asserted without measured before/after evidence.

## Reproduce the demonstration

The CSVs in `data/` contain independently generated fictional data. The dashboard is rendered from them by `build_warranty_demo.py`; run `python -m pip install -r requirements.txt` and then `python build_warranty_demo.py`. Eleven reconciliation and integrity checks pass; see [validation](outputs/VALIDATION.txt) and [metrics](outputs/metrics.json). The chart uses public U.S. Census Bureau cartographic state boundaries ([source](https://www.census.gov/geographies/mapping-files/2024/geo/carto-boundary-file.html), 2024 national 1:20,000,000, cb_2024_us_state_20m.zip). Geography is illustrative, not a representation of company markets.

**Tools in the established work:** Jira, Power BI, Excel, data modeling and process design. **Tools in this privacy-safe illustration:** Python, CSV and chart rendering. No proprietary files, credentials, actual costs or company names are included.

## Full analytical implementation

- [Read the complete data-generation, reconciliation and dashboard code](build_warranty_demo.py), including the geographic and Pareto chart construction.
- [Data and metric definitions](IMPLEMENTATION.md) explain the settlement-cohort grain, denominator, aggregation and chart calculations.
- [Monthly cohort summary](outputs/monthly_cohort_summary.csv), [phase summary](outputs/phase_summary.csv) and [state summary](outputs/state_summary.csv) are the intermediate results behind the dashboard.
