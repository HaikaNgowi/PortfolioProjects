CREATE VIEW dim_lot AS
SELECT l.lot_id,c.community,m.market,m.state,m.region,m.market_type,l.sale_type,
       l.contract_date,l.planned_start,l.actual_start,l.settlement_date,
       CASE WHEN l.settlement_date IS NOT NULL THEN 'Settled'
            WHEN l.actual_start IS NOT NULL THEN 'Started' ELSE 'Not started' END AS lot_status
FROM lot l JOIN community c USING(community_id) JOIN market m USING(market_id);

CREATE VIEW dim_scope AS
SELECT DISTINCT phase || ' / ' || category AS scope_key, phase, category FROM part
UNION SELECT DISTINCT phase || ' / Unallocated',phase,'Unallocated' FROM part;

CREATE VIEW fact_planned_demand AS
SELECT o.option_id,o.lot_id,p.phase || ' / ' || p.category AS scope_key,
       o.sku,p.part_name,o.work_area,o.option_name,p.unit,l.planned_start,b.planned_qty,
       ROUND(b.planned_qty*(b.material_unit_cents+b.labor_unit_cents)/100.0,2) AS planned_estimate
FROM planned_backlog b JOIN lot_option o USING(option_id)
JOIN lot l USING(lot_id) JOIN part p USING(sku)
WHERE l.actual_start IS NULL AND l.settlement_date IS NULL;

CREATE VIEW open_work_internal AS
WITH received AS (
    SELECT work_id,SUM(received_qty) AS qty FROM delivery,settings
    WHERE received_on<=report_date GROUP BY work_id
), installed AS (
    SELECT work_id,SUM(installed_qty) AS qty FROM installation,settings
    WHERE installed_on<=report_date GROUP BY work_id
), progress AS (
    SELECT e.work_id,o.lot_id,p.phase || ' / ' || p.category AS scope_key,
      p.sku,p.part_name,o.work_area,o.option_name,p.unit,s.scheduled_date,d.report_date,
      e.planned_qty,COALESCE(r.qty,0) AS received_qty,COALESCE(i.qty,0) AS installed_qty,
      e.material_unit_cents,e.labor_unit_cents
    FROM started_estimate e JOIN lot_option o USING(option_id) JOIN lot l USING(lot_id)
    JOIN part p USING(sku) CROSS JOIN settings d
    LEFT JOIN install_schedule s USING(work_id)
    LEFT JOIN received r USING(work_id) LEFT JOIN installed i USING(work_id)
    WHERE l.actual_start<=d.report_date AND (l.settlement_date IS NULL OR l.settlement_date>d.report_date)
)
SELECT *,planned_qty-installed_qty AS open_qty,
       MAX(received_qty-installed_qty,0) AS material_on_hand_qty
FROM progress WHERE installed_qty<planned_qty;

CREATE VIEW fact_install_readiness AS
WITH queues AS (
 SELECT work_id,lot_id,scope_key,sku,part_name,work_area,option_name,unit,report_date,scheduled_date,
        date(scheduled_date,'-' || ((CAST(strftime('%w',scheduled_date) AS INTEGER)+6)%7) || ' days') AS schedule_week,
        planned_qty,received_qty,installed_qty,open_qty,material_on_hand_qty,
        CASE WHEN scheduled_date IS NULL THEN 'Needs scheduling'
             WHEN scheduled_date<report_date THEN 'Overdue'
             WHEN scheduled_date=report_date THEN 'Due today'
             WHEN scheduled_date<=date(report_date,'+14 days') THEN 'Next 14 days'
             ELSE 'Later' END AS due_status,
        CASE WHEN material_on_hand_qty>=open_qty THEN 'Material ready'
             WHEN material_on_hand_qty>0 THEN 'Partially supplied'
             ELSE 'Waiting on material' END AS material_status,
        ROUND(open_qty*(material_unit_cents+labor_unit_cents)/100.0,2) AS open_estimate
 FROM open_work_internal
)
SELECT ROW_NUMBER() OVER (
 ORDER BY (scheduled_date IS NULL),scheduled_date,open_estimate DESC,work_id
) AS priority_order, * FROM queues;

-- Match on lot, phase, category and component only after each side is rolled up.
-- UNION ALL retains actual-only and estimate-only buckets, including unallocated postings.
CREATE VIEW settled_cost_cents AS
WITH estimates AS (
    SELECT l.lot_id,p.phase,p.category,'Material' AS component,
           e.planned_qty*e.material_unit_cents AS estimate_cents,0 AS actual_cents,0 AS posting_count
    FROM started_estimate e JOIN lot_option o USING(option_id) JOIN lot l USING(lot_id)
    JOIN part p USING(sku) CROSS JOIN settings s WHERE l.settlement_date<=s.report_date
    UNION ALL
    SELECT l.lot_id,p.phase,p.category,'Labor',
           e.planned_qty*e.labor_unit_cents,0,0
    FROM started_estimate e JOIN lot_option o USING(option_id) JOIN lot l USING(lot_id)
    JOIN part p USING(sku) CROSS JOIN settings s WHERE l.settlement_date<=s.report_date
), postings AS (
    SELECT a.lot_id,a.phase,COALESCE(a.category,'Unallocated') AS category,a.component,
           0 AS estimate_cents,a.posted_cents AS actual_cents,1 AS posting_count
    FROM ledger a JOIN lot l USING(lot_id) CROSS JOIN settings s
    WHERE l.settlement_date<=s.report_date AND a.posted_on<=s.report_date
), movement AS (
    SELECT * FROM estimates UNION ALL SELECT * FROM postings
)
SELECT lot_id,phase,category,component, SUM(estimate_cents) AS estimated_cents,
       SUM(actual_cents) AS actual_cents,SUM(posting_count) AS posting_count,
       SUM(actual_cents)-SUM(estimate_cents) AS variance_cents
FROM movement GROUP BY lot_id,phase,category,component;

CREATE VIEW fact_settled_cost AS
SELECT a.lot_id,a.phase || ' / ' || a.category AS scope_key,l.settlement_date,
       CAST(strftime('%Y',l.settlement_date) AS INTEGER) AS settlement_year,
       a.component,a.estimated_cents/100.0 AS estimated_spend,a.actual_cents/100.0 AS posted_spend,
       a.variance_cents/100.0 AS variance,a.posting_count,
       CASE WHEN a.category='Unallocated' THEN 'Unallocated posting'
            WHEN a.posting_count=0 THEN 'Estimate with no posting'
            ELSE 'Mapped posting' END AS cost_status
FROM settled_cost_cents a JOIN lot l USING(lot_id);
