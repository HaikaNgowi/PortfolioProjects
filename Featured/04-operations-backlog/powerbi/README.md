# Operations & Backlog — Power BI implementation

Documented from the final editable PBIX supplied by the project author. The raw PBIX is not included in the public-source candidate. The measure expressions are extracted from the stored semantic model, not reconstructed guesses. Checks below are independent calculations on embedded data, not a live Power BI/DAX-engine run.
## Report pages
- Backlog & Install Readiness
- Settled Lot Costs
- Price & RFQ Analysis

## Business model
Eight active many-to-one relationships connect the four facts to each shared dimension (single-direction); the option-level planned demand relationship is inactive. Trial Price is a disconnected calculated table with a 0.01 step. Scenario savings compare the baseline and scenario material costs, not a sum of row-level rounded savings; the measure returns blank when multiple scenarios are selected.

| Table | Rows in final model | Columns | Source |
|---|---:|---:|---|
| `Trial Price` | 1,000 | 1 | Calculated table |
| `dim_lot` | 2,195 | 12 | [`dim_lot.csv`](../data_and_model/powerbi_csv/dim_lot.csv) |
| `dim_scope` | 5 | 3 | [`dim_scope.csv`](../data_and_model/powerbi_csv/dim_scope.csv) |
| `fact_install_readiness` | 566 | 20 | [`fact_install_readiness.csv`](../data_and_model/powerbi_csv/fact_install_readiness.csv) |
| `fact_planned_demand` | 467 | 11 | [`fact_planned_demand.csv`](../data_and_model/powerbi_csv/fact_planned_demand.csv) |
| `fact_price_scenarios` | 2,115 | 23 | [`fact_price_scenarios.csv`](../data_and_model/powerbi_csv/fact_price_scenarios.csv) |
| `fact_settled_cost` | 11,910 | 10 | [`fact_settled_cost.csv`](../data_and_model/powerbi_csv/fact_settled_cost.csv) |

### Relationships (excluding automatic date tables)
The entries below retain the actual stored direction, cardinality and active status. From is typically the many side; the single-direction filter propagates from the one side to the many side.
| From | To | Cardinality | Active | Filter |
|---|---|---|---|---|
| `fact_planned_demand[lot_id]` | `dim_lot[lot_id]` | M:1 | Yes | Single |
| `fact_planned_demand[scope_key]` | `dim_scope[scope_key]` | M:1 | Yes | Single |
| `fact_install_readiness[lot_id]` | `dim_lot[lot_id]` | M:1 | Yes | Single |
| `fact_install_readiness[scope_key]` | `dim_scope[scope_key]` | M:1 | Yes | Single |
| `fact_price_scenarios[lot_id]` | `dim_lot[lot_id]` | M:1 | Yes | Single |
| `fact_price_scenarios[scope_key]` | `dim_scope[scope_key]` | M:1 | Yes | Single |
| `fact_price_scenarios[option_id]` | `fact_planned_demand[option_id]` | M:1 | No | Single |
| `fact_settled_cost[lot_id]` | `dim_lot[lot_id]` | M:1 | Yes | Single |
| `fact_settled_cost[scope_key]` | `dim_scope[scope_key]` | M:1 | Yes | Single |

Power BI also contains 11 automatically generated date-table relationships, omitted here to keep the business model readable.

## DAX and Power Query
- [Business DAX](business_dax.dax): 12 measures, 0 business calculated columns, 1 business calculated tables. Original expressions retained.
- [Power Query M](power_query/): 6 import queries. Only the machine-specific data-folder path was replaced; use the corresponding CSV directory in your environment.

| Measure | Home table |
|---|---|
| Planned Lots | `fact_planned_demand` |
| Planned Estimate | `fact_planned_demand` |
| Scheduled Open Items | `fact_install_readiness` |
| Needs Scheduling | `fact_install_readiness` |
| Scheduled Material Gaps | `fact_install_readiness` |
| Estimated Spend | `fact_settled_cost` |
| Posted Spend | `fact_settled_cost` |
| Cost Variance | `fact_settled_cost` |
| Current Material Cost | `fact_price_scenarios` |
| Scenario Material Cost | `fact_price_scenarios` |
| Forecast Savings | `fact_price_scenarios` |
| Trial Price Savings | `fact_price_scenarios` |

## Selected verification from the final embedded data
| Check | Result |
|---|---:|
| Planned lots | 110 |
| Planned estimate | $1,876,959.73 |
| Scheduled open items | 522 |
| Needs scheduling | 44 |
| Scheduled material gaps | 283 |
| 2025 estimated spend | $8,663,393.08 |
| 2025 posted spend | $8,984,186.76 |
| 2025 cost variance | $320,793.68 |
| FL-102: Clear Glen: all modeled regions | $4,416.92 |
| FL-102: Clear Glen: lower-cost regions only | $7,904.69 |
| FL-102: Incumbent price proposals | $-1,213.19 |
| FL-102: Keep current terms | $0.00 |
| FL-102: Oakwater: quoted region only | $6,717.06 |

Synthetic demonstration; forecast cost differences are modeled, not company savings.
