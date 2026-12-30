# Procurement Intelligence: Which Suppliers Need Attention First?

**Which suppliers need attention first, and what evidence should procurement bring to the conversation?** I built a two-page Power BI report that separates delivery risk from above-contract pricing and shows the order lines behind each finding.

**Scope:** Five complete calendar years (2021–2025), 25,946 fictional purchase-order lines, and 12 suppliers. This is a synthetic demonstration, not an employer report or a claim of realized savings.

## What the December 2025 review surfaced

**Alder Reach Supply: prioritize delivery follow-up.** Alder had the highest received spend, about **$992,485**, over the three months ending December 2025. Only **79 of 188** due order lines (**42.0%**) arrived on time and in full. I’d start with the late and incomplete lines to see whether the misses cluster around particular orders before asking for a corrective plan.

**Cedar Span Components: review purchase-order pricing.** Cedar delivered **91.0%** of due lines on time and in full. Its positive PO price differences still totaled **$26,180.58** in Q4, or **12.4%** of the matched contract benchmark. I’d start with Panels grade 3 (**$2,663.12** above contract), cross-check effective contract dates against the PO lines, and confirm any exceptions with the buyer. This analysis compares order prices, not invoices.

![Supplier Priorities, December 2025](../images/supplier-priorities.png)

*Supplier Priorities: the selected month drives the rolling scorecard and spend by category. The five-year trend charts retain their full history.*

## From the dashboard to the order line

The Supplier Detail page lets a reviewer filter by supplier, see delivery outcomes and pricing differences, and find the PO lines behind them. The Q4 delivery view groups lines by **original due date**; the Q4 pricing view uses **PO order date**. Received spend uses **receipt date**. These dates answer different questions and are not interchangeable.

![Supplier Detail, Cedar Span in Q4 2025](../images/supplier-detail-cedar-span.png)

*Supplier Detail: Cedar Span selected, with delivery status by due month and above-contract PO lines in Q4 2025.*

## How the analysis was built and checked

SQL uses receipt events to find when an order line was fulfilled, joins each PO line to the contract price in effect on the order date, and calculates separate rolling delivery, pricing, and spend ranks. Power BI uses shared supplier and item lookups while keeping receipt, delivery, and pricing tables separate. I used weighted on-time-in-full rates so suppliers with very few orders don’t distort the overall result.

The reproducible package includes the SQLite database, synthetic-data generator, SQL, CSVs, data dictionary, and **35 passing checks**. Checks include split receipts, contract-price exceptions, spend reconciliation, and reproducing the source data. The technical README explains how to run them.
