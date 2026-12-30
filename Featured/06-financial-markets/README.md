# Financial Markets & Portfolio Analysis

**Business question:** How do fixed portfolio allocations change historical growth, volatility and downside risk?

This is the current implementation of the original ETF analysis. It compares six individual assets and three fixed-weight allocation scenarios, with monthly rebalancing, rolling risk measures, drawdowns and correlation. The updated notebook uses consistent definitions and no environment-specific paths or notebook installation cells.

## Explore
- [Updated notebook](financeanalysis.ipynb)
- [Analysis source](analysis.py) · [Unit tests](test_analysis.py) · [Requirements](requirements.txt)
- [Original published chart](../../Projects/Finance-Project/cumulative_growth_monthly.png) and [original case materials](../../Projects/Finance-Project/)

![Existing published SPY cumulative-growth visualization](../../Projects/Finance-Project/cumulative_growth_monthly.png)

## Historical allocation comparison

February 2016–March 2026 (122 complete months). Values are calculated from the same archived series.

| Allocation | CAGR | Annualized volatility | Sharpe (3% risk-free) | Max drawdown |
|---|---:|---:|---:|---:|
| 60/40 SPY/AGG | 9.53% | 9.99% | 0.67 | −20.05% |
| Equal weighted | 9.79% | 11.57% | 0.61 | −21.55% |
| Custom weighted | 10.39% | 11.98% | 0.64 | −23.01% |

The custom portfolio had the highest historical compounded growth in this comparison, with higher volatility and a deeper drawdown. The 60/40 allocation had the highest illustrative Sharpe ratio. These are descriptive historical outcomes, not forecasts.

## Run locally

Install Python dependencies from this folder: `python -m pip install -r requirements.txt`. Then run `python analysis.py` and `python test_analysis.py`. Open `financeanalysis.ipynb` in Jupyter to change weights and render the updated charts. The script saves a static four-panel overview and CSV calculations into the ignored `outputs/` folder, avoiding iframe-only visual outputs. These files are generated locally, not redistributed here.

The default input is the already-existing original cumulative ETF growth chart at `../../Projects/Finance-Project/iframe_figures/figure_13.html`. For authorized local data, set `FINANCE_INPUT` to the original chart or a monthly returns CSV with columns Date, SPY, EFA, IWM, AGG, VNQ, GLD. The fixed-archive verification expects 123 monthly observations February 2016–April 2026; April is excluded in the headline comparison because the original extraction cutoff was undocumented. No fresh market download is required. Review the source-data provider's terms before redistributing market observations or generated outputs.

## Analytical methods

- CAGR: geometric annualized compound growth over complete monthly observations.
- Volatility: monthly sample standard deviation annualized by the square root of 12.
- Sharpe: annualized arithmetic excess return over annualized volatility; illustrative 3% annual risk-free rate converted to an equivalent monthly rate.
- Drawdown: decline from the high-water mark, with initial wealth included.
- Monthly fixed-weight rebalancing; nonnegative weights must sum to one. No modeled commissions, taxes or additional costs.

Original headline CAGR and volatility reconciled against the original archived snapshot; five automated checks cover period scope, weight validation, initial drawdown, and weighted portfolio returns. This is educational historical analysis, not investment advice.
