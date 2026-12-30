-- 1. Final-quarter supplier priorities. Rank 1 = highest attention on each metric.
SELECT supplier_name, due_3m, ROUND(100*otif_3m_rate,1) AS otif_pct,
       delivery_risk_rank, ROUND(100*above_contract_3m_ratio,1) AS price_above_pct,
       price_risk_rank, received_spend_3m_cents/100.0 AS received_spend_usd,
       spend_exposure_rank, delivery_rank_status
FROM supplier_rankings WHERE period_id='2025-12'
ORDER BY spend_exposure_rank,supplier_id;

-- 2. Trace Cedar's positive Q4 contract variance to its PO lines.
SELECT line_id,ordered_on,item_id,qty,unit_cents,contract_cents,
       ordered_variance_cents/100.0 AS above_contract_usd
FROM contract_fact
WHERE supplier_id='S03' AND ordered_on>='2025-10-01' AND ordered_on<'2026-01-01'
  AND status='matched' AND ordered_variance_cents>0
ORDER BY ordered_variance_cents DESC,line_id LIMIT 20;

-- 3. Reconcile the June 2025 Power BI spend check to source receipts.
SELECT SUM(spend_cents)/100.0 AS received_spend_usd
FROM receipt_fact
WHERE received_on>='2025-06-01' AND received_on<'2025-07-01';

-- 4. Explain 2025-12 spend against the same month in the prior year.
SELECT category,uom, ROUND((current_cents-base_cents)/100.0,2) AS total_change_usd,
       ROUND(price_cents/100.0,2) AS price_usd, ROUND(volume_cents/100.0,2) AS volume_usd,
       ROUND(mix_cents/100.0,2) AS mix_usd, ROUND(new_item_cents/100.0,2) AS new_in_period_usd,
       ROUND(exited_item_cents/100.0,2) AS absent_in_period_usd
FROM spend_bridge WHERE baseline='2024-12' AND current_period='2025-12'
ORDER BY category,uom;
