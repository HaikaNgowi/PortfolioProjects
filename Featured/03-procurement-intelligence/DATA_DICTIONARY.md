# Procurement Intelligence | Data dictionary

Dates are ISO calendar dates (YYYY-MM-DD); monthly keys are YYYY-MM. Monetary amounts end in `_cents` and represent fictional USD in cents; divide by 100 for dollar display. Rates and ratios are decimal fractions. Empty CSV cells correspond to SQL NULL, not zero.

## Source tables

| Table | Grain and keys | What to look for |
|---|---|---|
| supplier | One supplier; supplier_id | Fictional supplier name. |
| item | One product; item_id | Category and uom (unit of measure). |
| po_line | One PO line; line_id | Supplier, item, order date, original promise, quantity, and PO unit price. There is no separate PO header in this model. |
| receipt | One receipt event; receipt_id | Order line, event date, received quantity. Multiple events can satisfy one line. |
| promise_revision | One recorded revision; revision_id | Order line, date recorded, and revised due date. Date ties use the deterministic revision ID as the secondary order. |
| contract_price | One supplier-item price window; contract_id | valid_from inclusive, valid_to exclusive. An empty end is open-ended. An overlap is intentionally possible and is flagged downstream. |
| calendar_day | One date | Date, year, month number, quarter, period ID. Includes extra dates around the reporting window. |
| reporting_period | One reporting month; period_id | month_start inclusive and next_start exclusive. Exactly 60 reporting periods. |
| comparison | One baseline/current month pair | Previous-month and same-month-prior-year pairs for spend analysis. |

## Analytical exports

| CSV / view | Grain | Main value |
|---|---|---|
| receipt_fact | One receipt | Supplier, item, quantity, PO unit cost, spend, and order/due dates. Use received_on for spend date. |
| delivery_line_month | One line in its original due month | Original and revised promise, fulfillment date as of month close, received quantity, OTIF pass flags (1/0); revised flag may be NULL when not yet due on the revised date. |
| contract_fact | One PO line | Effective price match status and count, benchmark unit price if uniquely matched, ordered price variance, supplier, item, and order date. |
| spend_bridge | One month comparison × category × compatible unit | Baseline/current spend and five signed change components. The sum equals current minus baseline before display rounding. |
| supplier_monthly_scorecard | One supplier × report month | Due lines and passes, received spend, counted pricing rows and errors, matched price benchmark, positive and signed price variance. Aggregate rates using numerator sums ÷ denominator sums rather than averaging displayed rates. |
| supplier_rankings | One supplier × report month | 3-month weighted delivery rates, prior-window change, contract coverage, price ratio, and three independent ranks. NULL rank means not eligible; status says why. |
  
The database also exposes supporting views `receipt_spend`, `contract_check`, and `supplier_trailing_metrics`.

## Power BI starting model

Use **Supplier** and separate date roles for receipt and original due facts; add order date for contract metrics. Use a one-to-many relationship from Supplier to each fact. Use **Item** for receipt and contract facts. If delivery reporting needs category or item filters, bring `item_id` onto the delivery fact with a one-to-one PO-line lookup in Power Query, then relate Item to that fact. Use the original-due date for the delivery cohort even when showing revised-promise results. Import rankings as a monthly summary for a scorecard page or validate a DAX reproduction against it. Do not join receipt-level rows directly to delivery-line facts: a split receipt can multiply the order-line count.
