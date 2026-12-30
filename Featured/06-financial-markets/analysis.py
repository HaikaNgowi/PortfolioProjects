"""Financial Markets & Portfolio Analysis — fully reproducible calculation and visualization.

Default data: historical cumulative-growth chart already present in the original
portfolio. No network call is made by default. Only use data that you have
permission to access; generated figures and CSVs stay in an ignored local folder.

Each chart has its own function. The notebook contains these same functions
inline, with the stages executed separately for review and editing.
"""
# %% Setup and source data
from pathlib import Path
import argparse
import base64
import json
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, FuncFormatter

# Works from the canonical script and from either of the notebook locations.
ROOT = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
TICKERS = ["SPY", "EFA", "IWM", "AGG", "VNQ", "GLD"]
ASSET_NAMES = dict(zip(TICKERS, [
    "US large-cap equity", "Developed international equity", "US small-cap equity",
    "Investment-grade bonds", "US real estate", "Gold",
]))
RF_ANNUAL = .03
MONTHLY_RF = (1 + RF_ANNUAL) ** (1 / 12) - 1
SCENARIOS = {
    "60/40": {"SPY": .6, "AGG": .4},
    "Equal weight": {t: 1 / 6 for t in TICKERS},
    "Custom allocation": {"SPY": .5, "EFA": .3, "AGG": .2},
}
EXPLORATORY_WEIGHTS = {"SPY": .4, "AGG": .4, "GLD": .2}
ETF_COLORS = dict(zip(TICKERS, ["#70233D", "#336B69", "#6887A1", "#897546", "#BD7790", "#A85D35"]))
PORTFOLIO_COLORS = dict(zip(SCENARIOS, ["#70233D", "#336B69", "#738093"]))
INK, BACKGROUND = "#24262B", "#F7F4F5"
FIRST_MONTH, LAST_COMPLETE_MONTH = "2016-02", "2026-03"
LAST_ARCHIVED_MONTH = "2026-04"


def default_input():
    """Locate the original chart without assuming a personal absolute file path."""
    legacy = ROOT / "iframe_figures" / "figure_13.html"
    canonical = ROOT.parent.parent / "Projects" / "Finance-Project" / "iframe_figures" / "figure_13.html"
    from_repo_root = ROOT / "Projects" / "Finance-Project" / "iframe_figures" / "figure_13.html"
    return next((p for p in (legacy, canonical, from_repo_root) if p.is_file()), canonical)


def validate_returns(returns, include_final_observation=False):
    """Require complete, ordered, finite returns and the archived period.

    Accept a fixed complete-month replacement or the 123-observation archive.
    The last archived April 2026 observation may be partial and is excluded
    unless explicitly requested to reconcile the earlier version.
    """
    required = set(TICKERS)
    if set(returns.columns) != required or not isinstance(returns.index, pd.DatetimeIndex):
        raise ValueError("Expected date index and the six ETF columns")
    r = returns[TICKERS].sort_index().astype(float)
    periods = r.index.to_period("M")
    valid_months = [
        pd.period_range(FIRST_MONTH, LAST_COMPLETE_MONTH, freq="M").tolist(),
        pd.period_range(FIRST_MONTH, LAST_ARCHIVED_MONTH, freq="M").tolist(),
    ]
    if periods.tolist() not in valid_months or not r.index.is_unique:
        raise ValueError("Expected contiguous monthly observations from February 2016 through March or April 2026")
    if not np.isfinite(r.to_numpy()).all() or (r <= -1).any().any():
        raise ValueError("Return observations must be finite and greater than -100%")
    r.index = periods.to_timestamp("M")
    r.index.name = "Date"
    if include_final_observation:
        return r
    return r.loc[:LAST_COMPLETE_MONTH]


def recover_archived_returns(path):
    """Recover one-month total returns from the original cumulative-growth chart.

    Plotly serializes older arrays as JSON numbers and newer arrays as base64
    binary data. Recover both. The first cumulative growth value has a base of
    1; each subsequent return equals current wealth / previous wealth minus 1.
    This does not recreate daily prices that were not preserved.
    """
    content = Path(path).read_text(encoding="utf-8")
    marker = "Plotly.newPlot("
    if marker not in content:
        raise ValueError("Expected the original cumulative ETF growth chart")
    args = content.rsplit(marker, 1)[-1].lstrip()
    decoder = json.JSONDecoder()
    _, end = decoder.raw_decode(args)  # plot container id
    remaining = args[end:].lstrip()
    if not remaining.startswith(","):
        raise ValueError("Invalid archived chart")
    traces, _ = decoder.raw_decode(remaining[1:].lstrip())
    series = {}
    for trace in traces:
        name = trace.get("name")
        if name not in TICKERS:
            continue
        raw = trace["y"]
        values = (
            np.frombuffer(base64.b64decode(raw["bdata"], validate=True),
                          dtype=np.dtype("<" + raw["dtype"]))
            if isinstance(raw, dict) else np.asarray(raw, dtype=float)
        )
        series[name] = pd.Series(values, index=pd.to_datetime(trace["x"]))
    if set(series) != set(TICKERS):
        raise ValueError("Archived chart is missing one or more ETFs")
    growth = pd.DataFrame(series)[TICKERS].sort_index()
    if not np.isfinite(growth.to_numpy()).all() or not (growth > 0).all().all():
        raise ValueError("Invalid cumulative growth observations")
    returns = growth.pct_change(fill_method=None)
    returns.iloc[0] = growth.iloc[0] - 1
    returns.index.name = "Date"
    return returns


def load_returns(include_final_observation=False, source=None):
    """Load the existing chart or an authorized monthly-return CSV.

    CSV columns: Date, SPY, EFA, IWM, AGG, VNQ, GLD (returns as decimals).
    """
    path = Path(source or os.environ.get("FINANCE_INPUT", default_input()))
    if not path.is_file():
        raise FileNotFoundError(f"Supply authorized monthly returns or the original chart via FINANCE_INPUT: {path}")
    if path.suffix.lower() == ".csv":
        returns = pd.read_csv(path, index_col="Date", parse_dates=True)
    elif path.suffix.lower() == ".html":
        returns = recover_archived_returns(path)
    else:
        raise ValueError("Expected the authorized CSV or the existing HTML chart")
    return validate_returns(returns, include_final_observation)


def monthly_returns_from_daily_adjusted_prices(prices):
    """Original daily-to-monthly calculation, using split/dividend-adjusted prices.

    A month is represented by its final available trading-session adjusted
    close; January 2016 is the baseline needed for February 2016's return.
    No filling or interpolation across missing months is allowed.
    """
    if not isinstance(prices.index, pd.DatetimeIndex) or not prices.index.is_unique:
        raise ValueError("Expected a unique daily DatetimeIndex")
    if set(prices.columns) != set(TICKERS):
        raise ValueError("Expected all six adjusted-close ETF columns")
    prices = prices[TICKERS].sort_index().astype(float)
    prices = prices.loc["2016-01-01":"2026-03-31"]
    if not np.isfinite(prices.to_numpy()).all() or (prices <= 0).any().any():
        raise ValueError("Adjusted prices must be complete, finite and positive")
    months = prices.resample("ME").last()
    expected = pd.period_range("2016-01", LAST_COMPLETE_MONTH, freq="M").tolist()
    if months.index.to_period("M").tolist() != expected or months.isna().any().any():
        raise ValueError("Missing month(s); provide adjusted prices through March 2026")
    returns = months.pct_change(fill_method=None).iloc[1:]
    return validate_returns(returns)


def download_adjusted_prices():
    """Optional recreation of the original yfinance acquisition step.

    Disabled by default. Requires optional yfinance and network availability.
    Verify provider/data terms and permissions before running or distributing
    results. Adjusted closes use the provider's current adjustments and can
    differ from the historical archive; the default archive is the benchmark.
    """
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError("Install optional yfinance only if using authorized online data") from exc
    raw = yf.download(TICKERS, start="2016-01-01", end="2026-04-01",
                      auto_adjust=True, progress=False)
    if not isinstance(raw.columns, pd.MultiIndex) or "Close" not in raw.columns.get_level_values(0):
        raise ValueError("Expected adjusted Close columns from the data provider")
    prices = raw["Close"].copy().reindex(columns=TICKERS)
    prices.index.name = "Date"
    return prices


# %% Return, risk and portfolio mathematics
def weight_vector(r, weights):
    """Require long-only weights summing to one; absent allocations are zero."""
    if set(weights) - set(r.columns):
        raise ValueError("Unknown ticker")
    w = pd.Series(weights, dtype=float).reindex(r.columns, fill_value=0)
    if not np.isfinite(w).all() or (w < 0).any() or not np.isclose(w.sum(), 1):
        raise ValueError("Weights must be nonnegative and sum to one")
    return w


def normalize_weights(r, weights):
    """Explicitly normalize positive custom inputs (e.g. 50, 30, 20)."""
    w = pd.Series(weights, dtype=float)
    if set(w.index) - set(r.columns) or not np.isfinite(w).all() or (w < 0).any() or w.sum() <= 0:
        raise ValueError("Enter known ETF tickers and nonnegative weights with a positive total")
    return weight_vector(r, (w / w.sum()).to_dict()).to_dict()


def portfolio_returns(r, weights):
    """Weighted monthly asset returns; fixed target weights reset every month."""
    return r.dot(weight_vector(r, weights))


def wealth(r):
    """Growth of one unit of starting capital, including initial base 1."""
    growth = (1 + r).cumprod()
    date = r.index[0] - pd.offsets.MonthEnd(1)
    initial = (
        pd.Series([1.0], index=[date], name=r.name)
        if isinstance(r, pd.Series)
        else pd.DataFrame([np.ones(r.shape[1])], index=[date], columns=r.columns)
    )
    return pd.concat([initial, growth])


def drawdown(r):
    """Relative loss from the preceding cumulative wealth high-water mark."""
    growth = wealth(r)
    return growth / growth.cummax() - 1


def metrics(r):
    """CAGR; annualized sample volatility; arithmetic excess-return Sharpe; max drawdown."""
    cagr = (1 + r).prod() ** (12 / len(r)) - 1
    volatility = r.std(ddof=1) * np.sqrt(12)
    sharpe = (r - MONTHLY_RF).mean() * 12 / volatility if volatility > 0 else np.nan
    return {
        "CAGR": cagr,
        "Annualized volatility": volatility,
        "Sharpe": sharpe,
        "Max drawdown": drawdown(r).min(),
    }


def rolling_metrics(r, window=12):
    """Trailing complete-window volatility and arithmetic Sharpe, both annualized."""
    vol = r.rolling(window).std(ddof=1) * np.sqrt(12)
    sharpe = (r.rolling(window).mean() - MONTHLY_RF) * 12 / vol.replace(0, np.nan)
    return pd.DataFrame({"Annualized volatility": vol, "Sharpe": sharpe})


def compounded_contribution(returns, weights):
    """Exact contributions to terminal dollar gain per $1 initially invested.

    At each month's start, multiply preceding portfolio wealth by that
    month's asset returns and target weights; sum by asset. Including the
    wealth factor yields an additive attribution to the compounded gain,
    unlike summing raw monthly percentage contributions.
    """
    weighted = returns.mul(weight_vector(returns, weights), axis="columns")
    port = weighted.sum(axis=1)
    lagged_wealth = wealth(port).shift(1).reindex(returns.index)
    monthly = weighted.mul(lagged_wealth, axis="index")
    by_asset = monthly.sum(axis=0)
    if not np.isclose(by_asset.sum(), wealth(port).iloc[-1] - 1):
        raise ArithmeticError("Contribution must reconcile to terminal wealth gain")
    return by_asset


def calculate_scenarios(r, allocations=SCENARIOS):
    portfolios = pd.DataFrame({name: portfolio_returns(r, w) for name, w in allocations.items()})
    portfolio_kpi = pd.DataFrame({c: metrics(portfolios[c]) for c in portfolios}).T
    etf_kpi = pd.DataFrame({c: metrics(r[c]) for c in r}).T
    contributions = pd.DataFrame({name: compounded_contribution(r, w) for name, w in allocations.items()})
    return portfolios, portfolio_kpi, etf_kpi, contributions


# %% Chart 1 and chart 2 — individual ETF cumulative performance
def style_axis(ax):
    ax.set_facecolor("white")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=.15)
    ax.set_axisbelow(True)


def make_figure(figsize=(11.5, 5.5)):
    fig, ax = plt.subplots(figsize=figsize, layout="constrained", facecolor=BACKGROUND)
    style_axis(ax)
    return fig, ax


def plot_spy_growth(r):
    fig, ax = make_figure()
    growth = wealth(r["SPY"])
    ax.plot(growth, color=ETF_COLORS["SPY"], linewidth=2.7, label="SPY")
    ax.axhline(1, color="#888888", linewidth=1, linestyle="--")
    ax.set(title="SPY | Growth of $1 invested", ylabel="Wealth multiple (×)")
    ax.legend(frameon=False)
    return fig


def plot_etf_growth(r):
    fig, ax = make_figure()
    for ticker in TICKERS:
        ax.plot(wealth(r[ticker]), label=ticker, linewidth=2, color=ETF_COLORS[ticker])
    ax.set(title="Six ETFs | Cumulative growth", ylabel="Wealth multiple (×)")
    ax.legend(frameon=False, ncol=3, loc="upper left")
    return fig


# %% Chart 3 — compare the fixed-weight portfolio allocations
def plot_scenario_growth(portfolios):
    fig, ax = make_figure()
    for name in portfolios:
        ax.plot(wealth(portfolios[name]), label=name, linewidth=2.3,
                color=PORTFOLIO_COLORS.get(name))
    ax.set(title="Portfolio scenarios | Cumulative growth", ylabel="Wealth multiple (×)")
    ax.legend(frameon=False, loc="upper left")
    return fig


# %% Chart 4 and chart 5 — risk-return trade-offs and scenario drawdown
def plot_risk_return(kpis):
    fig, ax = make_figure((10.5, 5.7))
    for name in kpis.index:
        ax.scatter(kpis.loc[name, "Annualized volatility"], kpis.loc[name, "CAGR"],
                   s=130, color=PORTFOLIO_COLORS.get(name), label=name)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=1))
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=1))
    ax.set(title="Portfolio risk versus return", xlabel="Annualized volatility", ylabel="CAGR")
    ax.legend(frameon=False, loc="upper left")
    ax.margins(.2)
    return fig


def plot_scenario_drawdown(portfolios):
    fig, ax = make_figure()
    for name in portfolios:
        ax.plot(drawdown(portfolios[name]), label=name, linewidth=1.8,
                color=PORTFOLIO_COLORS.get(name))
    ax.axhline(0, color="#888888", linewidth=.8)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set(title="Portfolio scenarios | Drawdowns", ylabel="Decline from prior peak")
    ax.legend(frameon=False, loc="lower left")
    return fig


# %% Chart 6 — rolling volatility, rolling Sharpe and custom allocation drawdown
def plot_rolling_risk(r, label, window=12):
    """Separate axes because Sharpe, volatility and drawdown use different units."""
    roll = rolling_metrics(r, window)
    fig, axes = plt.subplots(3, 1, figsize=(11.5, 8), sharex=True,
                             layout="constrained", facecolor=BACKGROUND)
    values = [roll["Annualized volatility"], roll["Sharpe"], drawdown(r)]
    names = [f"{window}-month rolling volatility", f"{window}-month rolling Sharpe", "Drawdown"]
    colors = ["#70233D", "#336B69", "#738093"]
    for i, (ax, value, name, color) in enumerate(zip(axes, values, names, colors)):
        style_axis(ax)
        ax.plot(value, linewidth=2, color=color)
        ax.set(ylabel=name)
        if i != 1:
            ax.yaxis.set_major_formatter(PercentFormatter(1))
        if i > 0:
            ax.axhline(0, linewidth=.8, color="#888888")
    fig.suptitle(f"{label} | Rolling risk and downside", fontsize=16, color=INK, fontweight="bold")
    return fig


# %% Charts 7 and 8 — allocation pie and terminal wealth contribution bar
def plot_allocation_pies(r, allocations):
    fig, axes = plt.subplots(1, len(allocations), figsize=(4.4 * len(allocations), 4.6),
                             squeeze=False, layout="constrained", facecolor=BACKGROUND)
    for ax, (name, weights) in zip(axes[0], allocations.items()):
        w = weight_vector(r, weights)
        w = w[w > 0]
        wedges, _, percentages = ax.pie(
            w, labels=w.index, autopct="%1.1f%%", startangle=90,
            colors=[ETF_COLORS[t] for t in w.index],
            textprops={"fontsize": 11, "color": INK},
            wedgeprops={"edgecolor": "white", "linewidth": 1.5},
        )
        for wedge, label in zip(wedges, percentages):
            rgb = np.array(wedge.get_facecolor()[:3])
            luminance = np.dot(np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4),
                               [.2126, .7152, .0722])
            label.set_color("white" if luminance < .18 else INK)
            label.set_fontweight("bold")
        ax.set_title(name, fontsize=13, fontweight="bold")
    fig.suptitle("Target portfolio allocations", fontsize=17, fontweight="bold", color=INK)
    fig.supxlabel("Equal weights are 1/6 each; displayed percentages are rounded.", fontsize=10, color=INK)
    return fig


def plot_contribution(contributions):
    """Exact compounded gain attribution: grouped asset bars for the scenarios."""
    fig, ax = make_figure((12.5, 6.1))
    x = np.arange(len(contributions.index))
    width = .8 / len(contributions.columns)
    for i, name in enumerate(contributions.columns):
        ax.bar(x + (i - (len(contributions.columns) - 1) / 2) * width,
               contributions[name], width=width, color=PORTFOLIO_COLORS.get(name), label=name)
    ax.set_xticks(x, contributions.index)
    ax.axhline(0, color="#888888", linewidth=.8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"${y:.2f}"))
    ax.set(title="Which assets drove the compounded portfolio gain?",
           ylabel="Contribution per initial $1 invested")
    ax.legend(frameon=False)
    return fig


# %% Chart 9 — correlation heatmap
def draw_correlation_ax(ax, returns):
    corr = returns.corr()
    im = ax.imshow(corr, vmin=-1, vmax=1, cmap="RdBu_r")
    ax.set_xticks(range(len(corr)), corr.columns)
    ax.set_yticks(range(len(corr)), corr.index)
    ax.set_title("ETF monthly-return correlations")
    ax.grid(False)
    for i in range(len(corr)):
        for j in range(len(corr)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center",
                    color="white" if abs(corr.iloc[i, j]) > .7 else INK, fontsize=10)
    return im


def plot_correlation(r):
    fig, ax = make_figure((8, 6.7))
    fig.colorbar(draw_correlation_ax(ax, r), ax=ax, shrink=.82, label="Pearson correlation")
    return fig


# %% Chart 10 — retained four-panel portfolio dashboard used in the case study
def plot_overview(r, portfolios, kpi):
    fig, axs = plt.subplots(2, 2, figsize=(13, 8), layout="constrained", facecolor=BACKGROUND)
    for ax in axs.flat:
        style_axis(ax)
    for col in portfolios:
        color = PORTFOLIO_COLORS.get(col)
        axs[0, 0].plot(wealth(portfolios[col]), label=col, color=color, lw=2)
        axs[1, 0].plot(drawdown(portfolios[col]) * 100, label=col, color=color, lw=1.7)
        axs[0, 1].scatter(kpi.loc[col, "Annualized volatility"] * 100, kpi.loc[col, "CAGR"] * 100,
                          s=95, color=color, label=col)
    axs[0, 0].set(title="Growth of $1 (monthly rebalancing)", ylabel="Growth multiple")
    axs[0, 0].legend(frameon=False)
    axs[1, 0].set(title="Drawdown from high-water mark", ylabel="% from peak")
    axs[0, 1].set(title="Risk versus return", xlabel="Annualized volatility (%)", ylabel="CAGR (%)")
    axs[0, 1].legend(frameon=False)
    fig.colorbar(draw_correlation_ax(axs[1, 1], r), ax=axs[1, 1], shrink=.75)
    fig.suptitle("Financial Markets & Portfolio Analysis | 2016–2026",
                 fontsize=19, fontweight="bold", color=INK)
    return fig


# %% Optional interactive Plotly counterparts to the original charts
def interactive_figures(r, portfolios, kpi, contributions, allocations, custom, exploratory):
    """Build interactive charts with hover, legend selection and zoom.

    Plotly is imported here rather than at startup so static reproduction
    works even when optional interactive dependencies are unavailable.
    HTML charts generated from third-party data remain local by default.
    """
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    def line_chart(data, title, yaxis, colors=None, percent=False):
        fig = go.Figure()
        for name in data.columns:
            fig.add_trace(go.Scatter(x=data.index, y=data[name], mode="lines",
                                     name=name, line={"color": (colors or {}).get(name)}))
        fig.update_layout(template="plotly_white", title=title, yaxis_title=yaxis,
                          xaxis_title="Month", hovermode="x unified")
        if percent:
            fig.update_yaxes(tickformat=".1%")
        return fig

    def rolling_chart(series, title):
        rm = rolling_metrics(series)
        fig = make_subplots(rows=3, cols=1, shared_xaxes=True,
                            subplot_titles=["12-month volatility", "12-month Sharpe", "Drawdown"])
        for i, (x, name) in enumerate([
            (rm["Annualized volatility"], "Volatility"), (rm["Sharpe"], "Sharpe"),
            (drawdown(series), "Drawdown")
        ], start=1):
            fig.add_trace(go.Scatter(x=x.index, y=x.values, mode="lines", name=name,
                                     line={"color": ["#70233D","#336B69","#738093"][i-1]}), row=i, col=1)
        fig.update_yaxes(tickformat=".1%", row=1, col=1)
        fig.update_yaxes(tickformat=".1%", row=3, col=1)
        fig.update_layout(template="plotly_white", title=title, height=800, showlegend=False)
        return fig

    output = {
        "spy_growth": line_chart(wealth(r[["SPY"]]), "SPY | Growth of $1", "Wealth multiple", ETF_COLORS),
        "etf_growth": line_chart(wealth(r), "Six ETFs | Cumulative growth", "Wealth multiple", ETF_COLORS),
        "scenario_growth": line_chart(wealth(portfolios), "Portfolio scenarios | Cumulative growth",
                                      "Wealth multiple", PORTFOLIO_COLORS),
        "scenario_drawdown": line_chart(drawdown(portfolios), "Portfolio scenarios | Drawdowns",
                                        "Decline from peak", PORTFOLIO_COLORS, percent=True),
        "rolling_custom_risk": rolling_chart(custom, "Custom allocation | Rolling risk and downside"),
        "rolling_exploratory_risk": rolling_chart(exploratory, "Exploratory allocation | Rolling risk and downside"),
    }
    risk = go.Figure()
    for name in kpi.index:
        risk.add_trace(go.Scatter(x=[kpi.loc[name, "Annualized volatility"]], y=[kpi.loc[name, "CAGR"]],
                                 mode="markers", name=name, marker={"size": 13, "color": PORTFOLIO_COLORS.get(name)}))
    risk.update_layout(template="plotly_white", title="Portfolio risk versus return",
                       xaxis_title="Annualized volatility", yaxis_title="CAGR")
    risk.update_xaxes(tickformat=".1%"); risk.update_yaxes(tickformat=".1%")
    output["risk_return"] = risk

    pies = make_subplots(rows=1, cols=len(allocations),
                         specs=[[{"type": "domain"} for _ in allocations]],
                         subplot_titles=list(allocations))
    for i, (name, w) in enumerate(allocations.items(), start=1):
        v = weight_vector(r, w)
        v = v[v > 0]
        pies.add_trace(go.Pie(labels=v.index, values=v, name=name,
                              marker={"colors": [ETF_COLORS[t] for t in v.index]},
                              textinfo="label+percent"), row=1, col=i)
    pies.update_layout(template="plotly_white", title="Target portfolio allocations")
    output["allocation_pies"] = pies

    bars = go.Figure()
    for name in contributions:
        bars.add_trace(go.Bar(x=contributions.index, y=contributions[name], name=name,
                              marker_color=PORTFOLIO_COLORS.get(name)))
    bars.update_layout(template="plotly_white", title="Asset contribution to compounded portfolio gain",
                       barmode="group", yaxis_title="Dollar contribution per initial $1")
    bars.update_yaxes(tickprefix="$")
    output["asset_contribution"] = bars

    corr = r.corr()
    heat = go.Figure(go.Heatmap(z=corr.values, x=corr.columns, y=corr.index,
                               colorscale="RdBu_r", zmin=-1, zmax=1, text=np.round(corr.values, 2),
                               texttemplate="%{text:.2f}"))
    heat.update_layout(template="plotly_white", title="ETF monthly-return correlations")
    output["correlation_heatmap"] = heat
    return output


# %% Export tables and charts
def save_figure(fig, export, name):
    export = Path(export)
    export.mkdir(parents=True, exist_ok=True)
    fig.savefig(export / f"{name}.png", dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def save_tables(export, r, portfolios, kpi, etf_kpi, contribution, exploratory, exploratory_weights):
    export = Path(export)
    export.mkdir(parents=True, exist_ok=True)
    kpi.to_csv(export / "portfolio_metrics.csv")
    etf_kpi.to_csv(export / "etf_metrics.csv")
    portfolios.to_csv(export / "portfolio_returns.csv")
    r.corr().to_csv(export / "correlations.csv")
    rolling_metrics(portfolios["Custom allocation"]).to_csv(export / "rolling_custom_metrics.csv")
    drawdown(portfolios).to_csv(export / "portfolio_drawdowns.csv")
    wealth(portfolios).to_csv(export / "portfolio_growth.csv")
    contribution.to_csv(export / "compounded_asset_contributions.csv")
    pd.DataFrame(SCENARIOS).reindex(TICKERS).fillna(0).to_csv(export / "target_weights.csv")
    rolling_metrics(exploratory).to_csv(export / "rolling_exploratory_metrics.csv")
    pd.Series(metrics(exploratory)).to_csv(export / "exploratory_metrics.csv", header=["Value"])
    pd.Series(exploratory_weights).to_csv(export / "exploratory_weights.csv", header=["Weight"])


def report(source=None, export=None, daily_prices=None, interactive=False,
           exploratory_weights=EXPLORATORY_WEIGHTS):
    """Run end-to-end with archived or authorized local data and save every chart."""
    if daily_prices is not None:
        prices = pd.read_csv(daily_prices, index_col="Date", parse_dates=True)
        r = monthly_returns_from_daily_adjusted_prices(prices)
    else:
        r = load_returns(source=source)
    portfolios, kpi, etf_kpi, contribution = calculate_scenarios(r)
    exploratory_weights = normalize_weights(r, exploratory_weights)
    exploratory = portfolio_returns(r, exploratory_weights)
    custom = portfolios["Custom allocation"]
    output = Path(export or ROOT / "outputs")
    output.mkdir(parents=True, exist_ok=True)
    save_tables(output, r, portfolios, kpi, etf_kpi, contribution, exploratory, exploratory_weights)
    # Every individual chart is regenerated, not read from a cached image.
    figures = {
        "spy_growth": plot_spy_growth(r),
        "etf_growth": plot_etf_growth(r),
        "scenario_growth": plot_scenario_growth(portfolios),
        "risk_return": plot_risk_return(kpi),
        "scenario_drawdown": plot_scenario_drawdown(portfolios),
        "rolling_custom_risk": plot_rolling_risk(custom, "Custom allocation"),
        "rolling_exploratory_risk": plot_rolling_risk(exploratory, "Exploratory allocation"),
        "allocation_pies": plot_allocation_pies(r, SCENARIOS),
        "asset_contribution": plot_contribution(contribution),
        "correlation_heatmap": plot_correlation(r),
        "portfolio_overview": plot_overview(r, portfolios, kpi),
    }
    for name, fig in figures.items():
        save_figure(fig, output, name)
    if interactive:
        for name, fig in interactive_figures(r, portfolios, kpi, contribution, SCENARIOS,
                                             custom, exploratory).items():
            # Standalone, local file that does not require a notebook renderer.
            # include_plotlyjs=True makes the HTML fully self-contained.
            fig.write_html(output / f"{name}.html", include_plotlyjs=True)
    print(kpi.to_string(float_format=lambda x: f"{x:.6f}"))
    print(f"Saved {len(figures)} static charts to {output}")
    return r, portfolios, kpi, etf_kpi


# %% Command-line entry point
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--source", type=Path, help="Authorized monthly returns CSV or original cumulative chart")
    source.add_argument("--daily-prices", type=Path, help="Authorized daily split/dividend-adjusted Close CSV")
    source.add_argument("--download", action="store_true", help="Optional authorized fresh yfinance download")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs")
    parser.add_argument("--interactive", action="store_true", help="Also create standalone Plotly HTML")
    parser.add_argument("--custom-weights", default=json.dumps(EXPLORATORY_WEIGHTS),
                        help='Exploratory allocation JSON, e.g. {"SPY":40,"AGG":40,"GLD":20}')
    args = parser.parse_args()
    daily = args.daily_prices
    if args.download:
        args.output.mkdir(parents=True, exist_ok=True)
        daily = args.output / "daily_adjusted_prices.csv"
        download_adjusted_prices().to_csv(daily)
    report(source=args.source, daily_prices=daily, export=args.output,
           interactive=args.interactive, exploratory_weights=json.loads(args.custom_weights))


if __name__ == "__main__":
    main()
