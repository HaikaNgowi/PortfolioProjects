-- Additive supplier, regional price history, and RFQ data for the synthetic model.
PRAGMA foreign_keys=ON;
CREATE TABLE supplier (
  supplier_id TEXT PRIMARY KEY, supplier_name TEXT NOT NULL UNIQUE
);
CREATE TABLE regional_supplier_award (
  sku TEXT REFERENCES part(sku), region TEXT NOT NULL,
  supplier_id TEXT NOT NULL REFERENCES supplier(supplier_id),
  PRIMARY KEY(sku,region)
);
CREATE TABLE contract_unit_price (
  sku TEXT REFERENCES part(sku), region TEXT NOT NULL,
  supplier_id TEXT REFERENCES supplier(supplier_id),
  valid_from TEXT NOT NULL, valid_to_exclusive TEXT,
  unit_cents INTEGER NOT NULL CHECK(unit_cents>0),
  CHECK(valid_to_exclusive IS NULL OR valid_to_exclusive>valid_from),
  PRIMARY KEY(sku,region,supplier_id,valid_from)
);
CREATE TABLE regional_quote (
  quote_round TEXT NOT NULL, sku TEXT REFERENCES part(sku), region TEXT NOT NULL,
  supplier_id TEXT REFERENCES supplier(supplier_id), quoted_on TEXT NOT NULL,
  valid_from TEXT NOT NULL, valid_to_exclusive TEXT NOT NULL,
  unit_cents INTEGER NOT NULL CHECK(unit_cents>0),
  CHECK(valid_to_exclusive>valid_from),
  PRIMARY KEY(quote_round,sku,region,supplier_id)
);
CREATE TABLE price_scenario (
  scenario_id INTEGER PRIMARY KEY, scenario TEXT NOT NULL,
  quote_round TEXT, policy TEXT NOT NULL CHECK(policy IN ('BASE','ALL','FAVORABLE')),
  effective_on TEXT NOT NULL
);
INSERT INTO supplier VALUES
 ('S01','Red Alder Flooring'),('S02','Foxtail Materials'),
 ('S03','Bridgewell Millwork'),('S04','Stillwater Surfaces'),
 ('S05','Clear Glen Flooring'),('S06','Oakwater Distribution');
INSERT INTO regional_supplier_award
SELECT sku,region,CASE WHEN category='Flooring' AND region='Midwest' THEN 'S02'
                       WHEN category='Flooring' THEN 'S01'
                       WHEN category='Cabinets' THEN 'S03' ELSE 'S04' END
FROM part CROSS JOIN (SELECT DISTINCT region FROM market);
WITH basis AS (
 SELECT sku,region,supplier_id,
 (CASE sku WHEN 'FL-101' THEN 695 WHEN 'FL-102' THEN 340 WHEN 'FL-103' THEN 195
           WHEN 'CB-201' THEN 15600 WHEN 'CB-202' THEN 13100
           WHEN 'CT-301' THEN 6750 WHEN 'CT-302' THEN 3000 END)
       + (CASE region WHEN 'Midwest' THEN -20 WHEN 'Southeast' THEN 25 ELSE 0 END) AS current_cents
 FROM regional_supplier_award
)
INSERT INTO contract_unit_price
SELECT sku,region,supplier_id,'2023-01-01','2025-07-01',current_cents-20 FROM basis
UNION ALL SELECT sku,region,supplier_id,'2025-07-01','2026-07-01',current_cents-10 FROM basis
UNION ALL SELECT sku,region,supplier_id,'2026-07-01',NULL,current_cents FROM basis;
INSERT INTO regional_quote VALUES
 ('RENEWAL','FL-102','Mid-Atlantic','S01','2026-12-08','2027-01-15','2027-06-01',355),
 ('RENEWAL','FL-102','Southeast','S01','2026-12-08','2027-01-15','2027-06-01',345),
 ('RENEWAL','FL-102','Midwest','S02','2026-12-09','2027-01-15','2027-06-01',328),
 ('RFQ','FL-102','Mid-Atlantic','S05','2026-12-10','2027-01-15','2027-06-01',309),
 ('RFQ','FL-102','Southeast','S05','2026-12-10','2027-01-15','2027-06-01',334),
 ('RFQ','FL-102','Midwest','S05','2026-12-10','2027-01-15','2027-06-01',359),
 ('LIMITED','FL-102','Mid-Atlantic','S06','2026-12-11','2027-01-15','2027-06-01',298);
INSERT INTO price_scenario VALUES
 (1,'Keep current terms',NULL,'BASE','2027-01-15'),
 (2,'Incumbent price proposals','RENEWAL','ALL','2027-01-15'),
 (3,'Clear Glen: all modeled regions','RFQ','ALL','2027-01-15'),
 (4,'Clear Glen: lower-cost regions only','RFQ','FAVORABLE','2027-01-15'),
 (5,'Oakwater: quoted region only','LIMITED','ALL','2027-01-15');

CREATE VIEW forecast_buy_lines AS
WITH demand AS (
 SELECT p.option_id,p.lot_id,p.scope_key,p.sku,p.part_name,p.unit,p.planned_qty,
   l.region,p.planned_start,s.report_date,
   -- Ten days before the planned start is a proxy, floored at today's report date.
   MAX(DATE(p.planned_start,'-10 days'),s.report_date) AS forecast_order_date
 FROM fact_planned_demand p JOIN dim_lot l USING(lot_id) CROSS JOIN settings s
)
SELECT * FROM demand
WHERE forecast_order_date < DATE(report_date,'+90 days');

CREATE VIEW price_scenario_inputs AS
WITH quote_matches AS (
 SELECT f.option_id,s.scenario_id,q.supplier_id,q.unit_cents,
   ROW_NUMBER() OVER(PARTITION BY f.option_id,s.scenario_id
                     ORDER BY q.unit_cents,q.supplier_id) AS quote_rank
 FROM forecast_buy_lines f CROSS JOIN price_scenario s
 JOIN regional_quote q ON q.quote_round=s.quote_round AND q.sku=f.sku AND q.region=f.region
  AND q.quoted_on<=f.report_date AND q.valid_from<=f.forecast_order_date
  AND q.valid_to_exclusive>f.forecast_order_date
 WHERE f.forecast_order_date>=s.effective_on
)
SELECT f.*,s.scenario_id,s.scenario,s.effective_on,s.quote_round,s.policy,
   a.supplier_id AS incumbent_id,c.unit_cents AS current_unit_cents,
   q.supplier_id AS candidate_id,q.unit_cents AS quote_unit_cents,
   CASE WHEN s.policy='BASE' THEN 'Current terms'
        WHEN NOT EXISTS(SELECT 1 FROM regional_quote t
                         WHERE t.quote_round=s.quote_round AND t.sku=f.sku) THEN 'Part not in quote'
        WHEN f.forecast_order_date<s.effective_on THEN 'Before effective date'
        WHEN q.supplier_id IS NULL THEN 'No valid regional quote'
        WHEN s.policy='FAVORABLE' AND q.unit_cents>=c.unit_cents THEN 'Kept lower incumbent price'
        ELSE 'Applied quote' END AS decision
FROM forecast_buy_lines f CROSS JOIN price_scenario s
JOIN regional_supplier_award a ON a.sku=f.sku AND a.region=f.region
JOIN contract_unit_price c ON c.sku=f.sku AND c.region=f.region AND c.supplier_id=a.supplier_id
 AND c.valid_from<=f.forecast_order_date
 AND (c.valid_to_exclusive IS NULL OR c.valid_to_exclusive>f.forecast_order_date)
LEFT JOIN quote_matches q ON q.option_id=f.option_id AND q.scenario_id=s.scenario_id AND q.quote_rank=1;

CREATE VIEW price_scenario_cents AS
WITH chosen AS (
 SELECT *,CASE WHEN decision='Applied quote' THEN candidate_id ELSE incumbent_id END AS chosen_id,
   CASE WHEN decision='Applied quote' THEN quote_unit_cents ELSE current_unit_cents END AS new_unit_cents
 FROM price_scenario_inputs
)
SELECT *,current_unit_cents*planned_qty AS baseline_cents,
 new_unit_cents*planned_qty AS forecast_cents,
 (current_unit_cents-new_unit_cents)*planned_qty AS saving_cents
FROM chosen;

CREATE VIEW fact_price_scenarios AS
SELECT p.scenario_id,p.scenario,p.lot_id,p.option_id,p.scope_key,p.region,p.sku,p.part_name,p.unit,
  p.forecast_order_date,p.effective_on,p.planned_qty AS forecast_qty,
  i.supplier_name AS current_supplier,q.supplier_name AS quoted_supplier,
  n.supplier_name AS scenario_supplier,p.decision,
  p.current_unit_cents/100.0 AS current_unit_cost,
  p.quote_unit_cents/100.0 AS quoted_unit_cost,
  p.new_unit_cents/100.0 AS scenario_unit_cost,
  (p.new_unit_cents-p.current_unit_cents)/100.0 AS unit_cost_change,
  p.baseline_cents/100.0 AS baseline_cost,p.forecast_cents/100.0 AS scenario_cost,
  p.saving_cents/100.0 AS savings
FROM price_scenario_cents p
JOIN supplier i ON i.supplier_id=p.incumbent_id
JOIN supplier n ON n.supplier_id=p.chosen_id
LEFT JOIN supplier q ON q.supplier_id=p.candidate_id;
