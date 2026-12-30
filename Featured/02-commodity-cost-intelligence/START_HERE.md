# Commodity & Cost Intelligence: HVAC and Windows & Door Products
This portfolio demonstration uses fictional procurement transactions and published benchmark observations, not an employer report.

## Open first
Extract the ZIP. Open **outputs/negotiation_report.html** in Chrome or Edge. It contains a Python-generated overview, seven category trend charts, negotiation queue and counteroffer calculator. No Python installation is needed to view it.

## Reproduce
In the extracted folder run:
```
python -m pip install -r requirements.txt
python analysis.py
python test_analysis.py
```
Or open the notebook (requires Jupyter; the notebook was syntax-checked but not executed in a native Jupyter kernel).

## Why this project is advanced
- 14 SKUs, 7 product groups, 3 regions, 60 months and 19,705 independently generated fictional invoices.
- Effective-dated contract rates applied with pandas merge_asof.
- Fixed Jan 2021 purchasing weights within each category (SKU/region): distinguish higher prices from changes in product mix. Don't average unlike product prices across categories.
- Different benchmark series for each group, observation provenance, explicit missing month handling and evidence tiers. The benchmark for two screen categories is shared, not double-counted as two separate official source series.
- Year-over-year changes; spend-weighted supplier proposals; separate positive matched gap and net matched gap; no unverified proxy/estimated rows in the matched KPI.
- Exact price versus volume/mix spend bridge by region/SKU. Price effect uses 2024 quantities; volume/mix effect uses 2025 prices, so the interaction is allocated to volume/mix.
- Interactive model holds historical annual quantities as a planning proxy, allowing demand and counteroffer changes; this is conditional scenario analysis rather than forecasting.
- Table of configurable SKUs, benchmark mappings and proposed price changes: data/products.csv. If changing product groups/benchmark IDs, update source data, event assumptions, chart layout and validation rules too.

## Data provenance (no employer source files)
All invoices, suppliers and commercial terms are fictional. External observations are public U.S. Bureau of Labor Statistics PPI data via FRED, monthly not seasonally adjusted, retrieved Dec 22, 2026 (current historical vintage). Historical window is 2021–2025. Source series and mapping:
- AC: PCU333415333415E, unitary AC except air-source heat pumps (https://fred.stlouisfed.org/series/PCU333415333415E).
- Furnaces: PCU333415333415C, warm-air furnaces including duct furnaces, humidifiers, electric comfort heating; broader category reference (https://fred.stlouisfed.org/series/PCU333415333415C).
- Ventilation: WPU11470145, industrial and commercial fans and blowers, an indicative proxy for residential exhaust fans (https://fred.stlouisfed.org/series/WPU11470145).
- Thermostats: WPU1181, automatic environmental controls for residential, commercial and appliance monitoring, a broader proxy (https://fred.stlouisfed.org/series/WPU1181).
- Metal windows: WPU107103, metal windows except storm sash (https://fred.stlouisfed.org/series/WPU107103).
- Door/window screens: PCU3323213323219, metal window and door screens except combination screens and metal weather strip (https://fred.stlouisfed.org/series/PCU3323213323219). 49 published months; last is Jan 2025. Estimated Feb–Dec 2025 analysis values use published broader metal doors, sash and trim WPU1071 growth (https://fred.stlouisfed.org/series/WPU1071), anchored to the last published screen level. The 11 missing official values remain blank. This is an illustrative linked proxy, not actual screen price history. It is explicitly charted as dashed and excluded from matched gap.

## What we can conclude
The modeled annual proposal exposure is $1,004,606 at a $13.67M baseline. Approximately 87.7% of baseline spend has a published product/category match (not proof of a supplier's individual costs). A/C is the largest matched positive quote gap, $352,955: 8% proposed vs 3.08% PPI. Metal window proposal is below its latest published benchmark change, and heating is close; neither is automatic acceptance. The matched *net* gap is $104,739, but smaller-than-benchmark increases elsewhere do not offset pricing questions on A/C. For the proxy and estimated groups, request documented supplier evidence rather than asserting a market-based gap is proven. Review actual specification changes, material costs, warranty, freight and contract terms before negotiating; no actual employee or employer data was used.

## Key files
data/products.csv – configurable product mappings and quote assumptions; market_ppi.csv – untouched published observations; synthetic_invoice_lines.csv – generated commercial records; contract_events.csv – independent effective-dated price steps.
outputs/benchmark_with_status.csv – original observations vs analysis/estimated values; category_monthly.csv – indices, YoY and evidence; quote_detail.csv – annual exposure; negotiation_queue.csv – weighted proposals and actions; spend_bridge.csv – reconciled price/volume-mix; metrics.json – KPIs.
