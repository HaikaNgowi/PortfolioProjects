# Saved visual field bindings

Source: final report definition; textboxes and decorative visuals omitted. Field references show the saved configuration, not a rendering.

## Supplier Priorities
- **tableEx** — Values: supplier_rankings.supplier_name; Values: supplier_rankings.delivery_risk_rank; Values: supplier_rankings.price_risk_rank; Values: supplier_rankings.spend_exposure_rank; Values: supplier_rankings.due_3m; Values: supplier_rankings.otif_3m_rate; Values: supplier_rankings.above_contract_3m_ratio; Values: supplier_rankings.Received Spend (3M)
- **lineChart** — Category: supplier_rankings.period_id; Y: Sum(supplier_rankings.otif_3m_rate)
- **lineChart** — Category: supplier_rankings.period_id; Y: Sum(supplier_rankings.above_contract_3m_ratio)
- **slicer** — Values: reporting_period.month_start
- **cardVisual** — Data: receipt_fact.Overview Received Spend (3M)
- **donutChart** — Category: receipt_fact.category; Y: receipt_fact.Overview Received Spend (3M)
- **cardVisual** — Data: supplier_rankings.DueLines3M
- **cardVisual** — Data: supplier_rankings.OTIF3M
- **cardVisual** — Data: supplier_rankings.AboveContract3M

## Supplier Detail
- **tableEx** — Values: delivery_line_month.line_id; Values: delivery_line_month.qty; Values: delivery_line_month.qty_received; Values: delivery_line_month.supplier_id; Values: delivery_line_month.Delivery Status; Values: delivery_line_month.original_due
- **columnChart** — Category: delivery_line_month.period_id.Variation.Date Hierarchy.Year; Category: delivery_line_month.period_id.Variation.Date Hierarchy.Month; Series: delivery_line_month.Delivery Status; Y: CountNonNull(delivery_line_month.line_id)
- **clusteredBarChart** — Category: item.item_name; Y: contract_fact.Above Contract Dollars
- **tableEx** — Values: contract_fact.line_id; Values: contract_fact.ordered_on; Values: item.item_name; Values: contract_fact.Above Contract Dollars
- **advancedSlicerVisual** — Values: supplier.supplier_name
