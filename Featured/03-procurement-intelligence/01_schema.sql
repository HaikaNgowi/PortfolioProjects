PRAGMA foreign_keys = ON;
BEGIN;
CREATE TABLE supplier(supplier_id TEXT PRIMARY KEY, supplier_name TEXT NOT NULL);
CREATE TABLE item(item_id TEXT PRIMARY KEY, item_name TEXT NOT NULL, category TEXT NOT NULL, uom TEXT NOT NULL);
CREATE TABLE po_line(
  line_id TEXT PRIMARY KEY, supplier_id TEXT NOT NULL REFERENCES supplier, item_id TEXT NOT NULL REFERENCES item,
  ordered_on TEXT NOT NULL, original_due TEXT NOT NULL CHECK(original_due >= ordered_on),
  qty INTEGER NOT NULL CHECK(qty > 0), unit_cents INTEGER NOT NULL CHECK(unit_cents > 0)
);
CREATE TABLE receipt(
  receipt_id TEXT PRIMARY KEY, line_id TEXT NOT NULL REFERENCES po_line,
  received_on TEXT NOT NULL, qty INTEGER NOT NULL CHECK(qty > 0)
);
CREATE TABLE promise_revision(
  revision_id TEXT PRIMARY KEY, line_id TEXT NOT NULL REFERENCES po_line,
  recorded_on TEXT NOT NULL, revised_due TEXT NOT NULL
);
CREATE TABLE contract_price(
  contract_id TEXT PRIMARY KEY, supplier_id TEXT NOT NULL REFERENCES supplier, item_id TEXT NOT NULL REFERENCES item,
  valid_from TEXT NOT NULL, valid_to TEXT, unit_cents INTEGER NOT NULL CHECK(unit_cents > 0),
  CHECK(valid_to IS NULL OR valid_to > valid_from)
);
CREATE TABLE reporting_period(
  period_id TEXT PRIMARY KEY, month_start TEXT NOT NULL, next_start TEXT NOT NULL,
  CHECK(next_start > month_start)
);
CREATE TABLE comparison(baseline TEXT NOT NULL REFERENCES reporting_period, current_period TEXT NOT NULL REFERENCES reporting_period);
COMMIT;

CREATE TABLE calendar_day(date TEXT PRIMARY KEY, year INTEGER NOT NULL, month INTEGER NOT NULL,
 period_id TEXT NOT NULL, quarter INTEGER NOT NULL);
