-- Received spend is a PO-price proxy; keep one row per receipt event.
CREATE VIEW receipt_spend AS
SELECT r.receipt_id,r.line_id,r.received_on,p.supplier_id,p.item_id,
       r.qty,p.unit_cents,r.qty*p.unit_cents AS spend_cents
FROM receipt r JOIN po_line p ON p.line_id=r.line_id;

-- One row per order line and report month. Both delivery rates use the
-- original-due cohort, so revised promises cannot move a line out of it.
CREATE VIEW delivery_line_month AS
WITH cohort AS (
  SELECT t.period_id,t.next_start,p.* FROM reporting_period t
  JOIN po_line p ON p.original_due>=t.month_start AND p.original_due<t.next_start
),
rev AS (
  SELECT c.period_id,c.line_id,v.revised_due,
    ROW_NUMBER() OVER(PARTITION BY c.period_id,c.line_id
                      ORDER BY v.recorded_on DESC,v.revision_id DESC) AS rn
  FROM cohort c JOIN promise_revision v ON v.line_id=c.line_id AND v.recorded_on<c.next_start
),
running AS (
  SELECT c.period_id,c.line_id,c.qty AS ordered_qty,r.received_on,
    SUM(r.qty) OVER(PARTITION BY c.period_id,c.line_id ORDER BY r.received_on,r.receipt_id
                    ROWS UNBOUNDED PRECEDING) AS running_qty
  FROM cohort c JOIN receipt r ON r.line_id=c.line_id AND r.received_on<c.next_start
),
filled AS (
  SELECT period_id,line_id,MIN(CASE WHEN running_qty>=ordered_qty THEN received_on END) AS fulfilled_on,
    MAX(running_qty) AS qty_received
  FROM running GROUP BY period_id,line_id
),
scored AS (
  SELECT c.period_id,c.line_id,c.supplier_id,c.original_due,
    COALESCE(v.revised_due,c.original_due) AS revised_due,
    f.fulfilled_on,COALESCE(f.qty_received,0) AS qty_received,c.qty,c.next_start
  FROM cohort c LEFT JOIN rev v ON v.period_id=c.period_id AND v.line_id=c.line_id AND v.rn=1
  LEFT JOIN filled f ON f.period_id=c.period_id AND f.line_id=c.line_id
)
SELECT period_id,line_id,supplier_id,original_due,revised_due,fulfilled_on,qty_received,qty,
  CASE WHEN fulfilled_on<=original_due THEN 1 ELSE 0 END AS original_otif,
  CASE WHEN revised_due>=next_start THEN NULL
       WHEN fulfilled_on<=revised_due THEN 1 ELSE 0 END AS revised_otif
FROM scored;

-- Half-open validity windows. Missing and ambiguous mappings remain visible.
CREATE VIEW contract_check AS
WITH candidates AS (
 SELECT p.line_id,p.qty,p.unit_cents,COUNT(c.contract_id) AS match_count,
        CASE WHEN COUNT(c.contract_id)=1 THEN MIN(c.unit_cents) END AS contract_cents
 FROM po_line p LEFT JOIN contract_price c ON c.supplier_id=p.supplier_id AND c.item_id=p.item_id
   AND p.ordered_on>=c.valid_from AND (p.ordered_on<c.valid_to OR c.valid_to IS NULL)
 GROUP BY p.line_id,p.qty,p.unit_cents
)
SELECT *, CASE match_count WHEN 0 THEN 'missing' WHEN 1 THEN 'matched' ELSE 'overlap' END AS status,
  (unit_cents-contract_cents)*qty AS ordered_variance_cents
FROM candidates;

-- Decompose spend on comparable items within category × unit of measure.
-- Price uses current quantities. Volume uses baseline weighted price.
-- Mix captures changes in item shares at baseline prices. New/exited items
-- are reported separately. Rounding is deferred until presentation.
CREATE VIEW spend_bridge AS
WITH m AS (
 SELECT cp.baseline,cp.current_period,i.category,i.uom,r.item_id,
  SUM(CASE WHEN t.period_id=cp.baseline THEN r.qty ELSE 0 END) AS q0,
  SUM(CASE WHEN t.period_id=cp.current_period THEN r.qty ELSE 0 END) AS q1,
  SUM(CASE WHEN t.period_id=cp.baseline THEN r.spend_cents ELSE 0 END) AS s0,
  SUM(CASE WHEN t.period_id=cp.current_period THEN r.spend_cents ELSE 0 END) AS s1
 FROM comparison cp JOIN reporting_period t ON t.period_id IN(cp.baseline,cp.current_period)
 JOIN receipt_spend r ON r.received_on>=t.month_start AND r.received_on<t.next_start
 JOIN item i ON i.item_id=r.item_id
 GROUP BY cp.baseline,cp.current_period,i.category,i.uom,r.item_id
),
w AS (
 SELECT *,
  SUM(CASE WHEN q0>0 AND q1>0 THEN s0 ELSE 0 END) OVER grp*1.0 /
  NULLIF(SUM(CASE WHEN q0>0 AND q1>0 THEN q0 ELSE 0 END) OVER grp,0) AS base_avg
 FROM m WINDOW grp AS(PARTITION BY baseline,current_period,category,uom)
)
SELECT baseline,current_period,category,uom,SUM(s0) AS base_cents,SUM(s1) AS current_cents,
 SUM(CASE WHEN q0>0 AND q1>0 THEN s1-q1*s0*1.0/q0 ELSE 0 END) AS price_cents,
 SUM(CASE WHEN q0>0 AND q1>0 THEN (q1-q0)*base_avg ELSE 0 END) AS volume_cents,
 SUM(CASE WHEN q0>0 AND q1>0 THEN q1*(s0*1.0/q0-base_avg) ELSE 0 END) AS mix_cents,
 SUM(CASE WHEN q0=0 THEN s1 ELSE 0 END) AS new_item_cents,
 SUM(CASE WHEN q1=0 THEN -s0 ELSE 0 END) AS exited_item_cents
FROM w GROUP BY baseline,current_period,category,uom;
-- Monthly metrics use their appropriate dates: receipts for spend,
-- original promise dates for delivery, and order dates for contract comparisons.
CREATE VIEW supplier_monthly_scorecard AS
WITH spend AS (
 SELECT t.period_id,r.supplier_id,SUM(r.spend_cents) AS received_spend_cents
 FROM reporting_period t JOIN receipt_spend r
 ON r.received_on>=t.month_start AND r.received_on<t.next_start
 GROUP BY t.period_id,r.supplier_id
), delivery AS (
 SELECT period_id,supplier_id,COUNT(*) AS due_lines,
        SUM(original_otif) AS original_otif_lines,COUNT(revised_otif) AS revised_scorable_lines,
        SUM(COALESCE(revised_otif,0)) AS revised_otif_lines
 FROM delivery_line_month GROUP BY period_id,supplier_id
), price AS (
 SELECT t.period_id,p.supplier_id,COUNT(*) AS ordered_lines,
   SUM(k.status='matched') AS priced_lines,
   SUM(k.status='missing') AS missing_price_lines,SUM(k.status='overlap') AS overlap_price_lines,
   SUM(CASE WHEN k.status='matched' THEN p.qty*k.contract_cents ELSE 0 END) AS benchmark_cents,
   SUM(CASE WHEN k.ordered_variance_cents>0 THEN k.ordered_variance_cents ELSE 0 END) AS above_contract_cents,
   SUM(COALESCE(k.ordered_variance_cents,0)) AS signed_price_variance_cents
 FROM reporting_period t JOIN po_line p ON p.ordered_on>=t.month_start AND p.ordered_on<t.next_start
 JOIN contract_check k ON k.line_id=p.line_id
 GROUP BY t.period_id,p.supplier_id
)
SELECT t.period_id,s.supplier_id,s.supplier_name,
 COALESCE(d.due_lines,0) AS due_lines,COALESCE(d.original_otif_lines,0) AS original_otif_lines,
 COALESCE(d.revised_scorable_lines,0) AS revised_scorable_lines,COALESCE(d.revised_otif_lines,0) AS revised_otif_lines,
 COALESCE(v.received_spend_cents,0) AS received_spend_cents,
 COALESCE(k.ordered_lines,0) AS ordered_lines,COALESCE(k.priced_lines,0) AS priced_lines,
 COALESCE(k.missing_price_lines,0) AS missing_price_lines,COALESCE(k.overlap_price_lines,0) AS overlap_price_lines,
 COALESCE(k.benchmark_cents,0) AS benchmark_cents,COALESCE(k.above_contract_cents,0) AS above_contract_cents,
 COALESCE(k.signed_price_variance_cents,0) AS signed_price_variance_cents,
 k.above_contract_cents*1.0/NULLIF(k.benchmark_cents,0) AS above_contract_ratio,
 d.original_otif_lines*1.0/NULLIF(d.due_lines,0) AS original_otif_rate,
 d.revised_otif_lines*1.0/NULLIF(d.revised_scorable_lines,0) AS revised_otif_rate
FROM reporting_period t CROSS JOIN supplier s
LEFT JOIN spend v ON v.period_id=t.period_id AND v.supplier_id=s.supplier_id
LEFT JOIN delivery d ON d.period_id=t.period_id AND d.supplier_id=s.supplier_id
LEFT JOIN price k ON k.period_id=t.period_id AND k.supplier_id=s.supplier_id;

CREATE VIEW supplier_trailing_metrics AS
WITH w AS (
 SELECT period_id,supplier_id,supplier_name,COUNT(*) OVER recent AS months_observed,
  SUM(due_lines) OVER recent AS due_3m,SUM(original_otif_lines) OVER recent AS otif_3m,
  SUM(due_lines) OVER prior AS due_prior_3m,SUM(original_otif_lines) OVER prior AS otif_prior_3m,
  COUNT(*) OVER prior AS prior_months_observed,
  SUM(priced_lines) OVER recent AS priced_3m,SUM(ordered_lines) OVER recent AS ordered_3m,
  SUM(above_contract_cents) OVER recent AS above_contract_3m_cents,
  SUM(benchmark_cents) OVER recent AS benchmark_3m_cents,
  SUM(received_spend_cents) OVER recent AS received_spend_3m_cents
 FROM supplier_monthly_scorecard
 WINDOW recent AS (PARTITION BY supplier_id ORDER BY period_id ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),
        prior AS (PARTITION BY supplier_id ORDER BY period_id ROWS BETWEEN 5 PRECEDING AND 3 PRECEDING)
)
SELECT *, otif_3m*1.0/NULLIF(due_3m,0) AS otif_3m_rate,
 above_contract_3m_cents*1.0/NULLIF(benchmark_3m_cents,0) AS above_contract_3m_ratio,
 priced_3m*1.0/NULLIF(ordered_3m,0) AS contract_coverage_3m,
 CASE WHEN months_observed=3 AND prior_months_observed=3 AND due_3m>=20 AND due_prior_3m>=20
 THEN otif_3m*1.0/due_3m-otif_prior_3m*1.0/due_prior_3m END AS otif_change_vs_prior_3m
FROM w;

-- Rank 1 means highest review priority for that metric. No combined score.
-- 20 lines and 80% coverage are portfolio assumptions, not industry standards.
CREATE VIEW supplier_rankings AS
WITH s AS (SELECT * FROM supplier_trailing_metrics),
delivery_rank AS (
 SELECT period_id,supplier_id,
  DENSE_RANK() OVER(PARTITION BY period_id ORDER BY ROUND(otif_3m_rate,6)) AS delivery_risk_rank
 FROM s WHERE months_observed=3 AND due_3m>=20
), price_rank AS (
 SELECT period_id,supplier_id,
  DENSE_RANK() OVER(PARTITION BY period_id ORDER BY ROUND(above_contract_3m_ratio,6) DESC) AS price_risk_rank
 FROM s WHERE months_observed=3 AND priced_3m>=20 AND contract_coverage_3m>=0.80
), spend_rank AS (
 SELECT period_id,supplier_id,
  DENSE_RANK() OVER(PARTITION BY period_id ORDER BY received_spend_3m_cents DESC) AS spend_exposure_rank
 FROM s WHERE months_observed=3 AND received_spend_3m_cents>0
)
SELECT s.*,d.delivery_risk_rank,p.price_risk_rank,v.spend_exposure_rank,
 CASE WHEN months_observed<3 THEN 'insufficient history'
      WHEN due_3m<20 THEN 'low delivery sample' ELSE 'ranked' END AS delivery_rank_status,
 CASE WHEN months_observed<3 THEN 'insufficient history'
      WHEN priced_3m<20 THEN 'low matched price sample'
      WHEN contract_coverage_3m<0.80 THEN 'low contract coverage' ELSE 'ranked' END AS price_rank_status
FROM s LEFT JOIN delivery_rank d USING(period_id,supplier_id)
LEFT JOIN price_rank p USING(period_id,supplier_id)
LEFT JOIN spend_rank v USING(period_id,supplier_id);

CREATE VIEW receipt_fact AS
SELECT r.*,i.category,i.uom,p.ordered_on,p.original_due
FROM receipt_spend r JOIN item i ON i.item_id=r.item_id JOIN po_line p ON p.line_id=r.line_id;
CREATE VIEW contract_fact AS
SELECT k.*,p.ordered_on,p.supplier_id,p.item_id
FROM contract_check k JOIN po_line p ON p.line_id=k.line_id;
