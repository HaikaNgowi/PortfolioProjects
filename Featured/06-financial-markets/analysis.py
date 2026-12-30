"""Reproducible revision of Haika Ngowi's historical ETF portfolio analysis."""
from pathlib import Path
import base64
import json
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
TICKERS = ['SPY','EFA','IWM','AGG','VNQ','GLD']
RF_ANNUAL = .03
SCENARIOS = {
    '60/40': {'SPY': .6, 'AGG': .4},
    'Equal weight': {t: 1/6 for t in TICKERS},
    'Custom allocation': {'SPY': .5, 'EFA': .3, 'AGG': .2},
}

def load_returns(include_final_observation=False, source=None):
    """Read an existing, authorized cumulative-growth chart or monthly returns CSV.
    The original chart is not redistributed in this folder; default uses the
    already-existing archived artifact in the original repository.
    """
    path = Path(source or os.environ.get("FINANCE_INPUT", ROOT.parent.parent / "Projects" / "Finance-Project" / "iframe_figures" / "figure_13.html"))
    if not path.is_file():
        raise FileNotFoundError(f"Supply an authorized monthly returns CSV or chart via FINANCE_INPUT; missing {path.name}")
    if path.suffix.lower() == ".csv":
        r = pd.read_csv(path, index_col='Date', parse_dates=True)[TICKERS]
    elif path.suffix.lower() == ".html":
        content = path.read_text(encoding="utf-8")
        marker = "Plotly.newPlot("
        if marker not in content:
            raise ValueError("Expected the original cumulative growth chart")
        args = content.rsplit(marker,1)[-1].lstrip()
        decoder=json.JSONDecoder()
        _, end=decoder.raw_decode(args)
        remaining=args[end:].lstrip()
        if not remaining.startswith(","):
            raise ValueError("Invalid archived chart")
        traces,_=decoder.raw_decode(remaining[1:].lstrip())
        series={}
        for trace in traces:
            name=trace.get("name")
            if name not in TICKERS: continue
            raw=trace["y"]
            values=(np.frombuffer(base64.b64decode(raw["bdata"], validate=True),dtype=np.dtype("<"+raw["dtype"])) if isinstance(raw,dict) else np.asarray(raw,dtype=float))
            series[name]=pd.Series(values,index=pd.to_datetime(trace["x"]))
        growth=pd.DataFrame(series)[TICKERS]
        if growth.isna().any().any() or not (growth>0).all().all():
            raise ValueError("Invalid cumulative growth observations")
        r=growth.pct_change()
        r.iloc[0]=growth.iloc[0]-1
        r.index.name="Date"
    else:
        raise ValueError("Use an authorized CSV or the existing HTML chart")
    assert r.index.is_unique and r.notna().all().all() and (r > -1).all().all()
    assert r.index.to_period('M').tolist() == pd.period_range('2016-02','2026-04',freq='M').tolist(), "Expected the fixed archived period"
    return r if include_final_observation else r.iloc[:-1]

def portfolio_returns(r, weights):
    if set(weights) - set(r.columns):
        raise ValueError('Unknown ticker')
    w = pd.Series(weights, dtype=float).reindex(r.columns, fill_value=0)
    if not np.isfinite(w).all() or (w<0).any() or not np.isclose(w.sum(),1):
        raise ValueError('Weights must be nonnegative and sum to one')
    return r.dot(w)

def wealth(r):
    growth = (1+r).cumprod()
    initial = pd.Series([1.0],index=[r.index[0]-pd.offsets.MonthEnd(1)]) if isinstance(r,pd.Series) else pd.DataFrame([np.ones(r.shape[1])],index=[r.index[0]-pd.offsets.MonthEnd(1)], columns=r.columns)
    return pd.concat([initial,growth])

def drawdown(r):
    g=wealth(r)
    return g/g.cummax()-1

def metrics(r):
    cagr = (1+r).prod()**(12/len(r))-1
    vol = r.std(ddof=1)*np.sqrt(12)
    monthly_rf = (1+RF_ANNUAL)**(1/12)-1
    sharpe = (r-monthly_rf).mean()*12/vol if vol>0 else np.nan
    return {'CAGR':cagr,'Annualized volatility':vol,'Sharpe':sharpe,'Max drawdown':drawdown(r).min()}

def rolling_metrics(r,window=12):
    vol=r.rolling(window).std()*np.sqrt(12)
    sharpe=(r.rolling(window).mean()-((1+RF_ANNUAL)**(1/12)-1))*12/vol.replace(0,np.nan)
    return pd.DataFrame({'Annualized volatility':vol,'Sharpe':sharpe})

def report():
    r=load_returns()
    portfolios=pd.DataFrame({name:portfolio_returns(r,w) for name,w in SCENARIOS.items()})
    kpi=pd.DataFrame({c:metrics(portfolios[c]) for c in portfolios}).T
    etf_kpi=pd.DataFrame({c:metrics(r[c]) for c in r}).T
    export=ROOT/'outputs';export.mkdir(exist_ok=True)
    kpi.to_csv(export/'portfolio_metrics.csv');etf_kpi.to_csv(export/'etf_metrics.csv')
    portfolios.to_csv(export/'portfolio_returns.csv');r.corr().to_csv(export/'correlations.csv')
    rolling_metrics(portfolios['Custom allocation']).to_csv(export/'rolling_custom_metrics.csv')
    colors=['#70233D','#336B69','#738093']
    fig,axs=plt.subplots(2,2,figsize=(13,8),layout='constrained',facecolor='#F7F4F5')
    for ax in axs.flat:
        ax.set_facecolor('white');ax.spines[['top','right']].set_visible(False);ax.grid(alpha=.15)
    for col,color in zip(portfolios,colors):
        axs[0,0].plot(wealth(portfolios[col]),label=col,color=color,lw=2)
        axs[1,0].plot(drawdown(portfolios[col])*100,label=col,color=color,lw=1.7)
        axs[0,1].scatter(kpi.loc[col,'Annualized volatility']*100,kpi.loc[col,'CAGR']*100,s=95,color=color,label=col)
    axs[0,0].set(title='Growth of $1 (monthly rebalancing)',ylabel='Growth multiple');axs[0,0].legend(frameon=False)
    axs[1,0].set(title='Drawdown from high-water mark',ylabel='% from peak')
    axs[0,1].set(title='Risk versus return',xlabel='Annualized volatility (%)',ylabel='CAGR (%)');axs[0,1].legend(frameon=False)
    corr=r.corr(); ax=axs[1,1]; im=ax.imshow(corr,vmin=-1,vmax=1,cmap='RdBu_r');ax.set_xticks(range(6),corr.columns);ax.set_yticks(range(6),corr.index);ax.set_title('ETF monthly-return correlations')
    for i in range(6):
        for j in range(6):ax.text(j,i,f'{corr.iloc[i,j]:.2f}',ha='center',va='center',color='white' if abs(corr.iloc[i,j])>.7 else '#24262B',fontsize=9)
    fig.colorbar(im,ax=ax,shrink=.75)
    fig.suptitle('Financial Markets & Portfolio Analysis | 2016–2026',fontsize=19,fontweight='bold',color='#24262B')
    fig.savefig(export/'portfolio_overview.png',dpi=145,bbox_inches='tight')
    plt.close(fig)
    print(kpi.to_string(float_format=lambda x:f'{x:.6f}'))
    return r, portfolios, kpi, etf_kpi

if __name__=='__main__':
    report()
