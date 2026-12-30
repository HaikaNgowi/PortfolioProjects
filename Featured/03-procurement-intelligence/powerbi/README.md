# Procurement Intelligence — Power BI implementation

Documented from the final editable PBIX supplied by the project author. The raw PBIX is not included in the public-source candidate. The measure expressions are extracted from the stored semantic model, not reconstructed guesses. Checks below are independent calculations on embedded data, not a live Power BI/DAX-engine run.
## Report pages
- Supplier Priorities
- Supplier Detail

## Business model
The supplier and item dimensions filter the appropriate facts. The active reporting-period relationship feeds precomputed rolling supplier metrics; the receipt-spend measure independently selects the matching receipt-date window. The receipt-to-order and receipt-to-delivery relationships are present but inactive. Delivery is by original due month; contract price variance is by order date.

| Table | Rows in final model | Columns | Source |
|---|---:|---:|---|
| `contract_fact` | 26,103 | 10 | [`contract_fact.csv`](../csv/contract_fact.csv) |
| `delivery_line_month` | 25,873 | 11 | [`delivery_line_month.csv`](../csv/delivery_line_month.csv) |
| `item` | 18 | 4 | [`item.csv`](../csv/item.csv) |
| `receipt_fact` | 33,387 | 12 | [`receipt_fact.csv`](../csv/receipt_fact.csv) |
| `reporting_period` | 60 | 3 | [`reporting_period.csv`](../csv/reporting_period.csv) |
| `supplier` | 12 | 2 | [`supplier.csv`](../csv/supplier.csv) |
| `supplier_rankings` | 720 | 23 | [`supplier_rankings.csv`](../csv/supplier_rankings.csv) |

### Relationships (excluding automatic date tables)
The entries below retain the actual stored direction, cardinality and active status. From is typically the many side; the single-direction filter propagates from the one side to the many side.
| From | To | Cardinality | Active | Filter |
|---|---|---|---|---|
| `supplier_rankings[supplier_id]` | `supplier[supplier_id]` | M:1 | Yes | Single |
| `delivery_line_month[supplier_id]` | `supplier[supplier_id]` | M:1 | Yes | Single |
| `contract_fact[supplier_id]` | `supplier[supplier_id]` | M:1 | Yes | Single |
| `contract_fact[item_id]` | `item[item_id]` | M:1 | Yes | Single |
| `receipt_fact[supplier_id]` | `supplier[supplier_id]` | M:1 | Yes | Single |
| `receipt_fact[line_id]` | `contract_fact[line_id]` | M:1 | No | Single |
| `receipt_fact[line_id]` | `delivery_line_month[line_id]` | M:1 | No | Single |
| `receipt_fact[item_id]` | `item[item_id]` | M:1 | Yes | Single |
| `supplier_rankings[period_id]` | `reporting_period[month_start]` | M:1 | Yes | Single |

Power BI also contains 11 automatically generated date-table relationships, omitted here to keep the business model readable.

## DAX and Power Query
- [Business DAX](business_dax.dax): 6 measures, 1 business calculated columns, 0 business calculated tables. Original expressions retained.
- [Power Query M](power_query/): 7 import queries. Only the machine-specific data-folder path was replaced; use the corresponding CSV directory in your environment.

| Measure | Home table |
|---|---|
| Received Spend (3M) | `supplier_rankings` |
| Above Contract Dollars | `contract_fact` |
| Overview Received Spend (3M) | `receipt_fact` |
| DueLines3M | `supplier_rankings` |
| OTIF3M | `supplier_rankings` |
| AboveContract3M | `supplier_rankings` |

## Selected verification from the final embedded data
| Check | Result |
|---|---:|
| PO lines (placed 2021–2025) | 25,946 |
| Total PO lines including edge-date cases | 26,103 |
| Alder Reach Q4 due order lines | 188 |
| Alder Reach Q4 original OTIF | 42.0% |
| Cedar Span Q4 above-contract dollars | $26,180.58 |
| Q4 received spend | $2,879,980.23 |
| Q4 due order lines (overview) | 1,293 |
| Q4 weighted original OTIF (overview) | 80.7% |

Synthetic demonstration; forecast cost differences are modeled, not company savings.
