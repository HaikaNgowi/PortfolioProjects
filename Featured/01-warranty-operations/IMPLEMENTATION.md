# Implementation: warranty spend analysis

The illustration is separately generated fictional data. The original established Power BI reporting and generalized Jira operating design are complementary work; the demonstration is not an export of the original report or an automated integration with Jira.

## Input grain and fields

| File | Grain and keys | Relevant measures and dates |
|---|---|---|
| [homes.csv](data/homes.csv) | One fictional home per unique home_id; state and sample market | Settlement date determines cohort. All settled homes, including homes with no claim, are retained. |
| [warranty_claims.csv](data/warranty_claims.csv) | One fictional claim per claim_id; each references a home_id | Claim date, phase, item, material_cents, labor_cents and total_cents. Amounts are stored as integer cents. |
| [Census state boundaries](data/cb_2024_us_state_20m.zip) | Public U.S. state shapes | Visualization only; state/market membership is fictional. |

## Reproduction and metric definitions

[build_warranty_demo.py](build_warranty_demo.py) seeds the generator to recreate 3,223 fictional settlements and 3,407 fictional claims. Claims occur from day 1 through day 90 after each settlement. The claim-to-home merge checks its many-to-one relationship. The cohort window is not a calendar-month ledger posting period, and it is not a measure of all warranty activity.

| Dashboard output | Calculation |
|---|---|
| Total spend | Sum claim total_cents / 100 |
| 2025 cohort spend | Sum total_cents for homes settled in 2025 / 100; their claims may occur after December |
| Average per settled home | Total fictional claim spend / all 3,223 settled homes |
| Monthly trends | Group each home by settlement month; separately sum joined claim cents; left-join to home counts and retain zero spend |
| Material/labor | Sum components / sum total claim costs |
| State spend per home | Sum state claim spend / all settled homes in the state; state outlines without modeled settlements are not given a false zero |
| Phase contribution | Sum claim costs grouped by phase, sorted descending |
| Item Pareto | Top 10 item totals and cumulative share of total spend across all items, not only the visible ten |

The Python code writes monthly, phase and state summaries, metrics JSON and the dashboard PNG. Eleven integrity and reconciliation checks verify unique keys, complete claim-to-home matching, the 90-day window, component reconciliation, and totals across all chart groups. See [validation](outputs/VALIDATION.txt).

## Decision flow

Identify a high-cost phase and item, narrow the evidence by geography/cohort, then examine individual claims and potential recurring causes. Review responsibility with relevant teams and suppliers. The separate generalized Jira diagram illustrates approval/direct routing, return or shipment evidence, defect review, payment handling and resolution. A closed loop is a process design, not proof of measured cost savings or faster turnaround.
