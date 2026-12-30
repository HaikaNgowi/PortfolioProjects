-- Soon-due material gaps by market. Late jobs remain visible.
SELECT m.market, SUM(CASE WHEN f.due_status='Overdue' THEN 1 ELSE 0 END) AS overdue_lines,
       COUNT(*) AS material_gap_lines
FROM fact_install_readiness f JOIN dim_lot m USING(lot_id)
WHERE f.material_status<>'Material ready' AND f.due_status IN ('Overdue','Due today','Next 14 days')
GROUP BY m.market ORDER BY material_gap_lines DESC, m.market;

-- Reconcile 2025 cost variance by phase and component.
SELECT s.phase,f.component,ROUND(SUM(f.estimated_spend),2) AS estimate,
       ROUND(SUM(f.posted_spend),2) AS posted,ROUND(SUM(f.variance),2) AS variance
FROM fact_settled_cost f JOIN dim_scope s USING(scope_key) WHERE f.settlement_year=2025
GROUP BY s.phase,f.component ORDER BY s.phase,f.component;


-- 3. Compare alternatives at the same forecast quantity for FL-102.
-- Positive savings = lower material cost. Scenarios are alternatives, not additive.
SELECT scenario,
       ROUND(SUM(baseline_cost),2) AS current_material_cost,
       ROUND(SUM(scenario_cost),2) AS scenario_material_cost,
       ROUND(SUM(savings),2) AS forecast_savings
FROM fact_price_scenarios
WHERE sku='FL-102'
GROUP BY scenario_id, scenario
ORDER BY forecast_savings DESC,scenario_id;

-- 4. Show exactly where a selective RFQ award avoids a price increase.
SELECT scenario,region,
       ROUND(SUM(baseline_cost),2) AS current_material_cost,
       ROUND(SUM(scenario_cost),2) AS scenario_material_cost,
       ROUND(SUM(savings),2) AS forecast_savings
FROM fact_price_scenarios
WHERE sku='FL-102'
  AND scenario IN ('Clear Glen: all modeled regions','Clear Glen: lower-cost regions only')
GROUP BY scenario_id,scenario,region
ORDER BY scenario_id,region;
