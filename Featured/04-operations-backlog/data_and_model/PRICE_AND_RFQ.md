# Price & RFQ Scenarios

**Synthetic contract negotiation example.** Which regions should take a proposed price or switch suppliers, and what would each decision do to the same 90-day forecast?

## Basis for the comparison
- One part can have different incumbent suppliers and contract rates by region. The SQL keeps dated supplier prices, regional awards, and dated quotes in separate tables. It matches the current contract on the forecast order date, then checks that the quote applies to that region, part, and date. The example material costs are USD per source unit.
- Forecast quantities come from current non-started lots. The working assumption is an order ten days before planned start, floored at the demo cutoff (December 16, 2026). The next 90 days are modeled. We assume the material has not been committed on a PO; the forecast does not net out commitments or predict new lots.
- January 15, 2027 is the first date a change may apply. Earlier purchases keep incumbent terms. The modeled forecast is prospective, not settled spend.
- **Unit cost change = scenario unit cost − incumbent unit cost.** **Savings = (incumbent unit cost − scenario unit cost) × the same forecast quantity.** Positive savings means the scenario costs less. Positions without a valid offer retain the incumbent at its current price, not zero. A full switch is priced only where coverage exists.
- Compare equivalent specifications, units, freight terms, and supplier qualifications before using this on a real decision. These are gross modeled material-price differences. Transition costs, freight, minimum-order charges, labor, and capacity risk are not modeled.

## What to build in Power BI
1. Load `powerbi_csv/fact_price_scenarios.csv`. Relate it to `dim_lot` on `lot_id` and `dim_scope` on `scope_key`, just like the other facts. Do not connect it to the planned-demand fact.
2. Add a single-select **SKU** slicer, starting on **FL-102** (luxury vinyl plank), a single-select **Scenario** slicer, and a region slicer using `dim_lot[region]`.
3. At top use baseline material cost, scenario material cost, and forecast savings. Add a region matrix with current and candidate supplier, effective date, current and proposed unit price, decision, and forecast cost/savings. For unit prices use a single-value display (not SUM); before-effective orders differ from eligible orders, so show separate rows by decision or effective date if needed. Leave cross-region unit price totals blank when rates differ.
4. Compare scenarios either by changing the single-select slicer, or in a separate comparison matrix with `scenario` on rows and no scenario slicer filtering that visual. Do not sum scenarios: each repeats the same demand. Keep the before-effective and no-quote decisions visible. Do not total quantities across different units.

```dax
Current Material Cost =
IF(HASONEVALUE(fact_price_scenarios[scenario]), SUM(fact_price_scenarios[baseline_cost]))

Scenario Material Cost =
IF(HASONEVALUE(fact_price_scenarios[scenario]), SUM(fact_price_scenarios[scenario_cost]))

Forecast Savings =
IF(HASONEVALUE(fact_price_scenarios[scenario]), SUM(fact_price_scenarios[savings]))

Current Unit Cost =
SELECTEDVALUE(fact_price_scenarios[current_unit_cost])

Proposed Unit Cost =
SELECTEDVALUE(fact_price_scenarios[quoted_unit_cost])

Applied Unit Cost =
SELECTEDVALUE(fact_price_scenarios[scenario_unit_cost])
```

## Optional live what-if: test one new FL-102 price
Add a new disconnected table (no relationships), and use its `Value` column as a single-select slicer. Its values are USD per square foot.

```dax
Trial Price = GENERATESERIES(0.00, 9.99, 0.01)
```

Add this measure on a separate card. Pick exactly one region from `dim_lot[region]`, FL-102, and a trial price. It compares only purchases on or after the scenario effective date; earlier purchases still cost the same, so contribute zero to savings.

```dax
Trial Price Savings =
VAR Trial = SELECTEDVALUE('Trial Price'[Value])
RETURN
    IF(
        SELECTEDVALUE(fact_price_scenarios[sku]) = "FL-102"
            && HASONEVALUE(dim_lot[region])
            && NOT ISBLANK(Trial),
        CALCULATE(
            SUMX(
                FILTER(
                    fact_price_scenarios,
                    fact_price_scenarios[forecast_order_date] >= fact_price_scenarios[effective_on]
                ),
                (fact_price_scenarios[current_unit_cost] - Trial)
                    * fact_price_scenarios[forecast_qty]
            ),
            REMOVEFILTERS(fact_price_scenarios[scenario]),
            fact_price_scenarios[scenario_id] = 1
        )
    )
```

Expected check: **Mid-Atlantic at $3.09** gives **$4,957.83** in trial savings. This is a separate what-if, not an edit to a supplier quote or one of the five scenario results. The DAX is starter code to test in Power BI Desktop.

## First finding to look for
Clear Glen quotes **$3.09** in the Mid-Atlantic vs **$3.40** now, **$3.34** in the Southeast vs **$3.65**, and **$3.59** in the Midwest vs **$3.20**. The cheaper regions save **$7,904.69** together. Switching all three regions still saves **$4,416.92**, but the Midwest increase gives back **$3,487.77**. Oakwater's quote only covers the Mid-Atlantic, so its scenario keeps the incumbents elsewhere. See `PRICE_REPORT_CHECKS.txt` for the baseline, renewal, and RFQ totals.
