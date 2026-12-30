PRAGMA foreign_keys=ON;
CREATE TABLE settings (report_date TEXT NOT NULL PRIMARY KEY);
INSERT INTO settings VALUES ('2026-12-16');
CREATE TABLE market (
  market_id TEXT PRIMARY KEY, market TEXT NOT NULL, state TEXT NOT NULL,
  region TEXT NOT NULL, market_type TEXT NOT NULL);
CREATE TABLE community (community_id TEXT PRIMARY KEY, community TEXT NOT NULL,
  market_id TEXT REFERENCES market(market_id) NOT NULL);
CREATE TABLE lot (lot_id TEXT PRIMARY KEY, community_id TEXT REFERENCES community(community_id) NOT NULL,
  sale_type TEXT NOT NULL, contract_date TEXT, planned_start TEXT NOT NULL,
  actual_start TEXT, settlement_date TEXT,
  CHECK (settlement_date IS NULL OR (actual_start IS NOT NULL AND settlement_date>=actual_start)),
  CHECK ((sale_type='Sold')=(contract_date IS NOT NULL)));
CREATE TABLE part (sku TEXT PRIMARY KEY, part_name TEXT NOT NULL, category TEXT NOT NULL,
  phase TEXT NOT NULL, unit TEXT NOT NULL);
CREATE TABLE lot_option (option_id TEXT PRIMARY KEY, lot_id TEXT REFERENCES lot(lot_id) NOT NULL,
  sku TEXT REFERENCES part(sku) NOT NULL, work_area TEXT NOT NULL, option_name TEXT NOT NULL,
  UNIQUE(lot_id,work_area,sku));
CREATE TABLE planned_backlog (option_id TEXT PRIMARY KEY REFERENCES lot_option(option_id),
  planned_qty INTEGER NOT NULL CHECK(planned_qty>0),
  material_unit_cents INTEGER NOT NULL, labor_unit_cents INTEGER NOT NULL);
CREATE TABLE started_estimate (work_id TEXT PRIMARY KEY,
  option_id TEXT UNIQUE NOT NULL REFERENCES lot_option(option_id),
  planned_qty INTEGER NOT NULL CHECK(planned_qty>0),
  material_unit_cents INTEGER NOT NULL, labor_unit_cents INTEGER NOT NULL);
CREATE TABLE install_schedule (work_id TEXT PRIMARY KEY REFERENCES started_estimate(work_id), scheduled_date TEXT NOT NULL);
CREATE TABLE delivery (event_id INTEGER PRIMARY KEY, work_id TEXT NOT NULL REFERENCES started_estimate(work_id),
  received_on TEXT NOT NULL, received_qty INTEGER NOT NULL CHECK(received_qty>0));
CREATE TABLE installation (event_id INTEGER PRIMARY KEY, work_id TEXT NOT NULL REFERENCES started_estimate(work_id),
  installed_on TEXT NOT NULL, installed_qty INTEGER NOT NULL CHECK(installed_qty>0));
CREATE TABLE ledger (posting_id INTEGER PRIMARY KEY, lot_id TEXT NOT NULL REFERENCES lot(lot_id),
  phase TEXT NOT NULL, category TEXT, component TEXT NOT NULL, posted_on TEXT NOT NULL,
  posted_cents INTEGER NOT NULL, posting_type TEXT NOT NULL);
