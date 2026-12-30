# Implementation: commodity and cost intelligence

The complete workflow is available as a [Python script](analysis.py) and as [readable notebook cells](Commodity_Cost_Intelligence.ipynb), including code for all visuals and the interactive report. Changes to the script can be reflected in the notebook with python build_notebook.py. See [the setup guide](START_HERE.md) for public source identifiers and source-quality caveats.

## Computational flow

| Function | Input and output grain | What it does |
|---|---|---|
| inputs | Product per SKU; benchmark per series and month | Parse typed dates, validate unique series-months, positive observations, source coverage and product references. |
| build_benchmark | One series-month | Base index at January 2021; compute YoY changes. Maintain an explicit official value and separate analysis value for screen proxy extensions. |
| generate_transactions | One invoice line; one contract event per category/effective month | Deterministic fictional transactions; backward effective-date matching prevents applying future terms. A separate SKU mix shift creates a realistic composition issue. |
| analyze | Monthly SKU-region aggregates; category-month indices; 2024/2025 matched SKU-region rows; forecast SKU-region rows | Fixed-mix supplier price index, blended observed price, price/volume-mix decomposition, category market reference and exposure. |
| charts | Same analytical outputs | Matplotlib overview panels and small multiples; region/category exposure heatmap, annual proposal comparison, evidence mix, historical category indices. |
| report | Category-level quote summary and charts | Writes a standalone browser report with counteroffer and demand-volume controls plus benchmark-quality descriptions. |
| main | All inputs | Exports invoice/contract records, benchmark history, monthly analysis, spend bridge, detailed quote lines, negotiation summary and the metrics JSON. |

## Analytical definitions

- Fixed-mix price index: hold January 2021 SKU-and-region quantity at the base value and price it at each month’s observed unit price. Divide by the cost of that basket at January 2021 unit prices. This separates price changes from the deliberate shift toward higher-priced items.
- Raw price index: monthly dollars / monthly quantity, rebased to January 2021. Mix-shift effects may therefore differ from the fixed-mix index.
- Year-over-year market change: percentage change over 12 observations, with published versus proxy estimate status retained. Screen data ends January 2025; the broader index extends the scenario estimate, not the official price series.
- 2024–2025 spend bridge at comparable SKU-region grain: price effect = (current unit price − prior unit price) × prior quantity; volume/mix effect = (current quantity − prior quantity) × current unit price. Sum equals the spend difference before display rounding.
- Modeled 2026 baseline: actual fictional 2025 annual volumes at the December 2025 simulated unit price. Incremental quote = that baseline × the proposed rate. Indicative market increment = baseline × the market reference YoY change.
- Published-evidence gap: only rows with eligible product/category evidence and observed official YoY enter the matched calculation. Positive category-level gaps are summed separately from the signed net gap. Broader proxies and estimates still appear in detail for review.
- Counteroffer controls: baseline × counteroffer rate × assumed demand ratio. Difference vs the quoted increase = (quote increment − baseline × counteroffer rate) × the same demand ratio. Negative values are meaningful. No guaranteed negotiated result or company savings is implied.

## Audit trail
[Source/estimate data](outputs/benchmark_with_status.csv) → [monthly analytical output](outputs/category_monthly.csv) → [quote detail](outputs/quote_detail.csv) / [spend bridge](outputs/spend_bridge.csv) → [category negotiation queue](outputs/negotiation_queue.csv) → [metrics](outputs/metrics.json). The [tests](test_analysis.py) independently verify eight source and analytical conditions. Outputs use fictional commercial records; public market movements are external references, not evidence of supplier-specific input cost.
