# Saved visual field bindings

Source: final report definition; textboxes and decorative visuals omitted. Field references show the saved configuration, not a rendering.

## Backlog & Install Readiness
- **cardVisual** — Data: fact_planned_demand.Planned Lots
- **cardVisual** — Data: fact_planned_demand.Planned Estimate
- **cardVisual** — Data: fact_install_readiness.Scheduled Open Items
- **cardVisual** — Data: fact_install_readiness.Needs Scheduling
- **pivotTable** — Columns: fact_install_readiness.schedule_week; Rows: dim_lot.market; Values: fact_install_readiness.Scheduled Material Gaps
- **tableEx** — Values: fact_install_readiness.work_id; Values: fact_install_readiness.lot_id; Values: fact_install_readiness.part_name; Values: fact_install_readiness.scheduled_date; Values: fact_install_readiness.material_status; Values: Sum(fact_install_readiness.open_qty); Values: fact_install_readiness.unit
- **slicer** — Values: dim_lot.market
- **slicer** — Values: dim_lot.community

## Settled Lot Costs
- **advancedSlicerVisual** — Values: fact_settled_cost.settlement_year
- **waterfallChart** — Category: dim_scope.phase; Y: fact_settled_cost.Cost Variance
- **pivotTable** — Rows: dim_scope.phase; Rows: dim_scope.category; Rows: dim_lot.lot_id; Values: Sum(fact_settled_cost.estimated_spend); Values: fact_settled_cost.Posted Spend; Values: fact_settled_cost.Cost Variance
- **advancedSlicerVisual** — Values: dim_lot.region
- **listSlicer** — Values: fact_settled_cost.component
- **cardVisual** — Data: fact_settled_cost.Posted Spend
- **cardVisual** — Data: fact_settled_cost.Estimated Spend

## Price & RFQ Analysis
- **advancedSlicerVisual** — Values: fact_price_scenarios.sku
- **listSlicer** — Values: fact_price_scenarios.scenario
- **cardVisual** — Data: fact_price_scenarios.Current Material Cost
- **cardVisual** — Data: fact_price_scenarios.Scenario Material Cost
- **cardVisual** — Data: fact_price_scenarios.Forecast Savings
- **clusteredBarChart** — Category: dim_lot.region; Y: fact_price_scenarios.Forecast Savings
- **tableEx** — Values: dim_lot.region; Values: fact_price_scenarios.current_supplier; Values: fact_price_scenarios.quoted_supplier; Values: fact_price_scenarios.current_unit_cost; Values: fact_price_scenarios.quoted_unit_cost; Values: fact_price_scenarios.decision
- **pivotTable** — Rows: fact_price_scenarios.scenario; Values: fact_price_scenarios.Scenario Material Cost
- **slicer** — Values: Trial Price.Value
- **slicer** — Values: dim_lot.region
