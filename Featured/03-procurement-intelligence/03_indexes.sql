CREATE INDEX idx_po_supplier_order ON po_line(supplier_id,ordered_on);
CREATE INDEX idx_po_ordered ON po_line(ordered_on);
CREATE INDEX idx_po_due ON po_line(original_due);
CREATE INDEX idx_receipt_date ON receipt(received_on);
CREATE INDEX idx_receipt_line_date ON receipt(line_id,received_on,receipt_id);
CREATE INDEX idx_revision_line_recorded ON promise_revision(line_id,recorded_on,revision_id);
CREATE INDEX idx_contract_supplier_item_valid ON contract_price(supplier_id,item_id,valid_from,valid_to);
