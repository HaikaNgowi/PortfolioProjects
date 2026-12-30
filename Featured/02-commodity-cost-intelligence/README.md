# Commodity & Cost Intelligence

**Business question:** How much of a proposed supplier price increase is supported by relevant market evidence?

The model combines 19,705 fictional commercial invoice lines, contract events and published market indices. It uses fixed-product baselines, effective-date matching, benchmark coverage screening and price-volume-mix decomposition. Under the modeled proposal, the incremental cost is about $1.005M; 87.7% benchmark coverage and a $352,955 positive matched gap help prioritize negotiations. Market indices are not proof of a supplier's own costs.

- [Python analysis](analysis.py) · [Notebook](Commodity_Cost_Intelligence.ipynb) · [Tests](test_analysis.py)
- [Overview chart](outputs/portfolio_overview.png) · [Negotiation queue](outputs/negotiation_queue.csv) · [Validation](outputs/VALIDATION.txt)
- [Run instructions and data definitions](START_HERE.md)

Inputs include fictional transactions and published reference observations; derived estimates are labeled separately. Findings are illustrative, not realized company savings.
