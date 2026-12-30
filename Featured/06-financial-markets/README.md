# Financial Markets & Portfolio Analysis

**Business question:** How do fixed portfolio allocations change historical growth, volatility and downside risk?

The original project compared six ETF asset classes and fixed-weight portfolio scenarios. This detailed revision retains the original calculation and visualization flow, separating source reconstruction, return calculations, allocation scenarios, rolling risk, drawdowns, allocation breakdown, compounded contribution and correlation. It preserves the existing case-study comparison while adding clear, reusable code for every chart.

## Explore

- [Detailed Jupyter notebook](financeanalysis.ipynb) — inline source, calculations and each plot, with editable custom weights.
- [Complete Python analysis](analysis.py) — run all calculations and export the individual visuals in one command.
- [Unit tests](test_analysis.py) · [Requirements](requirements.txt)
- [Original published static chart](../../Projects/Finance-Project/cumulative_growth_monthly.png) · [Historical project materials](../../Projects/Finance-Project/)

![Existing published SPY cumulative-growth visualization](../../Projects/Finance-Project/cumulative_growth_monthly.png)

## Historical allocation comparison

February 2016–March 2026 (122 complete monthly returns). Figures are calculated from the same archived series.

| Allocation | CAGR | Annualized volatility | Sharpe (3% annual risk-free) | Max drawdown |
|---|---:|---:|---:|---:|
| 60/40 SPY/AGG | 9.53% | 9.99% | 0.67 | −20.05% |
| Equal weight across six ETFs | 9.79% | 11.57% | 0.61 | −21.55% |
| Custom SPY/EFA/AGG (50/30/20) | 10.39% | 11.98% | 0.64 | −23.01% |

The custom portfolio had the highest historical compounded growth in this comparison, with higher volatility and a deeper drawdown. The 60/40 allocation had the highest illustrative Sharpe ratio. These are descriptive historical outcomes, not forecasts or investment recommendations.

## Run locally

From a cloned repository, open this directory:

    python -m pip install -r requirements.txt
    python analysis.py
    python test_analysis.py
    jupyter notebook financeanalysis.ipynb

The Python script regenerates the analysis from the archive (no network download required), and saves eleven PNG visualizations and twelve numerical outputs in the ignored local outputs/ folder. Every figure is created by code, not a pre-generated asset. The detailed notebook does the same work step by step and displays each static chart. To generate interactive, standalone Plotly HTML counterparts as well:

    python analysis.py --interactive

For a separate editable scenario:

    python analysis.py --custom-weights '{"SPY":40,"AGG":40,"GLD":20}'

The notebook can also change weights directly. The exploratory mix is normalized explicitly and separate from the three headline scenarios.

### Visuals created by the analysis

| Output name | What the chart answers |
|---|---|
| spy_growth | How did the original SPY example compound over time? |
| etf_growth | How do the six ETFs compare on a common starting balance? |
| scenario_growth | How did the fixed allocations compare historically? |
| risk_return | What volatility accompanied each compound growth rate? |
| scenario_drawdown | When and how far did portfolio values drop from earlier highs? |
| rolling_custom_risk | How did trailing 12-month volatility, Sharpe and drawdown evolve for the 50/30/20 mix? |
| rolling_exploratory_risk | How does the independently editable alternative allocation compare over time? |
| allocation_pies | What target allocation underpins each scenario? |
| asset_contribution | Which assets contributed to terminal compounded dollar gains? |
| correlation_heatmap | How closely did the asset returns co-move? |
| portfolio_overview | Condensed four-panel view used for presentation. |

The first ten visualizations have standalone interactive HTML equivalents. The original allocation, contribution and heatmap examples used placeholder stocks; the new charts calculate these directly from the ETF data and scenario weights. Separate rolling axes prevent comparing volatility/drawdown percentages to the dimensionless Sharpe ratio. Output data and figures remain local and untracked by default.

## Data and source reconstruction

The default input is the already-existing cumulative six-ETF growth chart at ../../Projects/Finance-Project/iframe_figures/figure_13.html. Monthly returns are reconstructed from cumulative wealth ratios and are not a recreated daily price history. The original 123-month archive includes April 2026: it is excluded from the headline comparison because the original download cutoff was not documented.

A local authorized monthly-returns CSV with Date, SPY, EFA, IWM, AGG, VNQ, GLD columns (decimal returns; unique monthly rows, February 2016 through March or April 2026) can be specified via FINANCE_INPUT or:

    python analysis.py --source PATH_TO_AUTHORIZED_MONTHLY_RETURNS.csv

The original acquisition/aggregation flow is also included: daily split/dividend-adjusted prices can be supplied locally, and the final trading-session close per month is converted to monthly returns. Provide all six ETF series through March 2026 and use January 2016 as baseline.

    python analysis.py --daily-prices PATH_TO_AUTHORIZED_DAILY_ADJUSTED_CLOSES.csv

If the user is permitted to retrieve data directly and has network access, optional yfinance support is available:

    python -m pip install yfinance
    python analysis.py --download

The default archive does not require this optional dependency. Newly downloaded adjusted prices can differ from the archived snapshot because of provider changes. No fresh market download was needed to reproduce or test the historical case. Check source provider terms before redistributing market observations or derived output; this folder does not include newly recovered data or newly generated market charts.

## Analytical methods

- **Cumulative growth:** product of one plus monthly return, with initial wealth of one.
- **CAGR:** geometric annualized compound growth over complete months.
- **Volatility:** monthly sample standard deviation annualized by the square root of 12.
- **Sharpe:** annualized arithmetic excess return over annualized volatility; illustrative 3% annual rate converted to equivalent monthly rate.
- **Drawdown:** decline from the high-water mark, with initial wealth included.
- **Rolling risk:** trailing 12 complete months, no estimate for earlier incomplete windows.
- **Allocation:** monthly fixed-weight rebalancing, nonnegative weights total one, no modeled commissions, taxes or trading costs.
- **Compounded return attribution:** multiply weighted asset returns each month by beginning portfolio wealth and sum over time; exact additive attribution to ending wealth less one, not the sum of asset CAGRs.
- **Correlation:** pairwise Pearson correlations of complete monthly returns.

The tests cover the original archived CAGR and volatility, exact 122-month metrics, period and weights, initial loss, rolling risk, weighted return, exact compounded attribution, authorized input transformation, all static chart exports and interactive chart objects. This is an educational historical analysis, not investment advice.
