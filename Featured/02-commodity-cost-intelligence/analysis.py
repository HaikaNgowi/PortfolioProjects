"""Portfolio case 3 – Multi-category commodity price intelligence.
Public BLS data; fictional commercial records; screen proxy estimates are separate.
Run python analysis.py. See START_HERE.md for methodology.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter
from matplotlib.colors import LinearSegmentedColormap
import base64, json, html

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"; OUT=ROOT/"outputs"
MONTHS=pd.date_range("2021-01-01","2025-12-01",freq="MS")
REGIONS={"Mid-Atlantic":1.0,"Midwest":.97,"Southeast":1.04}
BUR,CHAR,TEAL,BG="#70233D","#24262B","#236B59","#F7F4F5"
SCREEN_ID="PCU3323213323219"; PROXY_ID="WPU1071"
SEED=42
def inputs():
    p=pd.read_csv(DATA/"products.csv")
    market=pd.read_csv(DATA/"market_ppi.csv",parse_dates=["month"]).sort_values(["series_id","month"])
    assert not market.duplicated(["series_id","month"]).any()
    assert market.ppi.gt(0).all() and p.sku.is_unique
    counts=market.groupby("series_id").size()
    assert counts[SCREEN_ID]==49 and counts.drop(SCREEN_ID).eq(60).all()
    assert set(p.benchmark_id).issubset(counts.index)
    return p,market

def build_benchmark(market):
    """Do not fill missing official data. Anchor a separate screen estimate to the
    Jan 2025 official value, then apply movements in the broader doors/sash/trim index.
    This is a scenario proxy, not a forecast of or substitute for published screen PPI.
    """
    s=market[market.series_id==SCREEN_ID].set_index("month").ppi.reindex(MONTHS)
    proxy=market[market.series_id==PROXY_ID].set_index("month").ppi.reindex(MONTHS)
    anchor=s.last_valid_index()
    estimated=s.loc[anchor]*proxy/proxy.loc[anchor]
    assert anchor==pd.Timestamp("2025-01-01")
    out=market[market.series_id!=PROXY_ID].rename(columns={"ppi":"official_ppi"}).copy()
    out["analysis_ppi"]=out.official_ppi
    out["observation_status"]="Published"
    missing=s[s.isna()].index
    add=pd.DataFrame({"series_id":SCREEN_ID,"month":missing,"official_ppi":np.nan,
        "analysis_ppi":estimated.loc[missing].values,"observation_status":"Proxy estimate"})
    out=pd.concat([out,add],ignore_index=True).sort_values(["series_id","month"])
    out["index"]=out.groupby("series_id").analysis_ppi.transform(lambda x:100*x/x.iloc[0])
    out["yoy"]=out.groupby("series_id").analysis_ppi.pct_change(12,fill_method=None)
    out["official_yoy"]=out.groupby("series_id").official_ppi.pct_change(12,fill_method=None)
    assert len(out)==360 and out.official_ppi.isna().sum()==11 and out.analysis_ppi.notna().all()
    return out

def generate_transactions(products):
    rng=np.random.default_rng(SEED)
    # Independently chosen fictional price steps: not estimated from BLS.
    events=[]
    dates=pd.to_datetime(["2021-01-01","2021-07-01","2022-01-01","2022-08-01","2023-07-01","2024-07-01","2025-07-01"])
    for i,cat in enumerate(products.category.unique()):
        factors=[1.,1.07+i*.005,1.20+i*.008,1.25+i*.01,1.28+i*.008,1.30+i*.01,1.36+i*.01]
        for date,f in zip(dates,factors): events.append((cat,date,f))
    events=pd.DataFrame(events,columns=["category","effective_month","factor"])
    lines=[]
    for i,month in enumerate(MONTHS):
        for sku in products.itertuples():
            premium=sku.Index%2==1
            for region,regional_factor in REGIONS.items():
                # Explicit mix shift toward higher-cost SKU, independent of market movements.
                n=max(3,int((5+i*.09) if premium else (11-i*.07))+int(rng.integers(-1,2)))
                for j in range(n):
                    qty=int(rng.integers(1,7)) if sku.family=="HVAC" else int(rng.integers(2,13))
                    lines.append((month,region,sku.sku,sku.category,qty,sku.base_price*regional_factor))
    tx=pd.DataFrame(lines,columns=["month","region","sku","category","qty_each","initial_unit_price"])
    tx=pd.merge_asof(tx.sort_values("month"),events.sort_values("effective_month"),
        left_on="month",right_on="effective_month",by="category",direction="backward")
    tx["unit_price"]=(tx.initial_unit_price*tx.factor).round(2)
    tx["spend"]=(tx.qty_each*tx.unit_price).round(2)
    tx["invoice_line_id"]=[f"SIM-{i+1:06d}" for i in range(len(tx))]
    tx["supplier"] = tx.category.map(dict(zip(products.category.unique(),["Summit Climate","Northfield Heating","Vireo Air","Pine Control","Cedar Window","Clearview Screens","Clearview Screens"])))
    tx=tx.merge(products[["sku","family"]],on="sku",validate="many_to_one")
    assert tx.invoice_line_id.is_unique and tx.qty_each.gt(0).all() and (tx.effective_month<=tx.month).all()
    return tx,events

def analyze(products,market,tx):
    keys=["family","category","region","sku"]
    m=tx.groupby(["month"]+keys,as_index=False).agg(qty=("qty_each","sum"),spend=("spend","sum"))
    m["price"]=m.spend/m.qty
    bas=m[m.month==MONTHS[0]][keys+["qty","price"]].rename(columns={"qty":"base_qty","price":"base_price"})
    m=m.merge(bas,on=keys,validate="many_to_one")
    assert m.groupby("month").size().eq(len(products)*len(REGIONS)).all()
    m["fixed_cost"]=m.price*m.base_qty;m["base_cost"]=m.base_price*m.base_qty
    cat=m.groupby(["family","category","month"],as_index=False).agg(qty=("qty","sum"),spend=("spend","sum"),fixed_cost=("fixed_cost","sum"),base_cost=("base_cost","sum"))
    cat["supplier_index"]=100*cat.fixed_cost/cat.base_cost
    cat["raw_price"]=cat.spend/cat.qty
    cat["raw_index"]=cat.groupby("category").raw_price.transform(lambda x:100*x/x.iloc[0])
    cat["supplier_yoy"]=cat.groupby("category").supplier_index.pct_change(12,fill_method=None)
    mapping=products[["family","category","benchmark_id","evidence"]].drop_duplicates()
    assert mapping.category.is_unique
    cat=cat.merge(mapping,on=["family","category"],validate="many_to_one")
    cat=cat.merge(market,left_on=["benchmark_id","month"],right_on=["series_id","month"],validate="many_to_one")
    yr=tx.assign(year=tx.month.dt.year).groupby(["year"]+keys,as_index=False).agg(qty=("qty_each","sum"),spend=("spend","sum"))
    yr["price"]=yr.spend/yr.qty
    bridge=yr.query("year==2024").merge(yr.query("year==2025"),on=keys,suffixes=("_24","_25"),validate="one_to_one")
    bridge["price_effect"]=(bridge.price_25-bridge.price_24)*bridge.qty_24
    bridge["volume_mix_effect"]=(bridge.qty_25-bridge.qty_24)*bridge.price_25
    assert np.allclose(bridge.price_effect+bridge.volume_mix_effect,bridge.spend_25-bridge.spend_24)
    plan=yr.query("year==2025")[keys+["qty"]].merge(m[m.month==MONTHS[-1]][keys+["price"]],on=keys,validate="one_to_one")
    plan=plan.merge(products[["sku","proposal_rate"]],on="sku",validate="many_to_one")
    plan=plan.merge(cat[cat.month==MONTHS[-1]][["category","evidence","yoy","official_yoy"]],on="category",validate="many_to_one")
    plan["baseline"]=plan.qty*plan.price
    plan["quote_increment"]=plan.baseline*plan.proposal_rate
    plan["indicative_increment"]=plan.baseline*plan.yoy
    plan["indicative_gap"]=plan.quote_increment-plan.indicative_increment
    # Only product/category published references are counted in matched gap.
    # Proxy and estimated rows remain visible but excluded from matched aggregate.
    plan["matched"]=plan.evidence.isin(["Product","Category"]) & plan.official_yoy.notna()
    plan["matched_gap"]=plan.indicative_gap.where(plan.matched)
    summary=plan.groupby(["family","category","evidence","matched"],as_index=False).agg(
        baseline=("baseline","sum"),quote_increment=("quote_increment","sum"),reference_increment=("indicative_increment","sum"),gap=("indicative_gap","sum"),market_rate=("yoy","first"))
    summary["weighted_quote"]=summary.quote_increment/summary.baseline
    summary["action"]=np.where(summary.matched,"Review against published category index",
                        np.where(summary.evidence=="Estimated","Request actual screen pricing evidence","Validate broader proxy and supplier costs"))
    assert summary.category.nunique()==7 and np.isclose(summary.quote_increment.sum(),plan.quote_increment.sum())
    assert plan.loc[~plan.matched,"matched_gap"].isna().all()
    assert cat.groupby("category").size().eq(60).all()
    return cat,bridge,plan,summary

def charts(cat,bridge,plan,summary):
    plt.rcParams.update({"text.parse_math":False,"font.size":10,"axes.spines.top":False,"axes.spines.right":False,"text.color":CHAR,"axes.facecolor":"white","figure.facecolor":BG,"axes.edgecolor":"#D5CDD0"})
    quote=summary.quote_increment.sum();matched=summary[summary.matched];net=matched.gap.sum();gap=matched.gap.clip(lower=0).sum();coverage=matched.baseline.sum()/summary.baseline.sum()
    fig=plt.figure(figsize=(16,10),layout="constrained")
    g=fig.add_gridspec(3,2,height_ratios=[.3,1,1])
    h=fig.add_subplot(g[0,:]);h.axis("off")
    h.text(0,.9,"PROCUREMENT DECISION LAB | HVAC + WINDOWS & DOORS",fontsize=13,color=BUR,fontweight="bold")
    h.text(0,.47,"Which supplier price proposals deserve a challenge?",fontsize=24,fontweight="bold")
    h.text(0,.04,f"${quote/1e6:.2f}M PROPOSED ANNUAL INCREASE   |   {coverage:.0%} PUBLISHED MATCH COVERAGE   |   ${gap/1e3:,.0f}K ABOVE-MARKET QUOTE GAP",fontsize=14,color=BUR,fontweight="bold")
    a=fig.add_subplot(g[1,0]);d=summary.sort_values("quote_increment");y=np.arange(len(d))
    a.barh(y,d.quote_increment/1000,color=BUR,height=.35,label="Proposal",align="center")
    a.barh(y+.36,d.reference_increment/1000,color=[TEAL if x else "#AFA4A9" for x in d.matched],height=.28,label="Published match / indicative proxy")
    a.set_yticks(y+.13,d.category);a.xaxis.set_major_formatter(FuncFormatter(lambda v,_:f"${v:,.0f}K"));a.grid(axis="x",alpha=.17)
    from matplotlib.patches import Patch
    a.legend(handles=[Patch(color=BUR,label="Proposal"),Patch(color=TEAL,label="Published match"),Patch(color="#AFA4A9",label="Indicative proxy / estimate")],frameon=False,loc="lower right",fontsize=9);a.set_title("01   Incremental annual cost | by category",loc="left",fontweight="bold")
    b=fig.add_subplot(g[1,1]);d=summary.sort_values("market_rate");y=np.arange(len(d))
    for i,r in enumerate(d.itertuples()):
        b.plot([r.market_rate*100,r.weighted_quote*100],[i,i],color="#B6A9AE",lw=2)
        b.scatter(r.market_rate*100,i,color=TEAL if r.matched else "#AFA4A9",s=60)
        b.scatter(r.weighted_quote*100,i,color=BUR,s=60)
    b.set_yticks(y,d.category+" · "+d.evidence);b.set_xlabel("Annual percentage change | teal published match; gray proxy; burgundy quote")
    b.xaxis.set_major_formatter(FuncFormatter(lambda v,_:f"{v:.0f}%"));b.grid(axis="x",alpha=.17);b.set_title("02   Supplier proposal vs. market reference",loc="left",fontweight="bold")
    c=fig.add_subplot(g[2,0]);piv=plan.pivot_table(index="category",columns="region",values="quote_increment",aggfunc="sum")/1000
    im=c.imshow(piv.values,aspect="auto",cmap=LinearSegmentedColormap.from_list("b",[BG,BUR]))
    c.set_xticks(range(len(piv.columns)),piv.columns);c.set_yticks(range(len(piv.index)),piv.index)
    for i in range(len(piv.index)):
        for j in range(len(piv.columns)):
            v=piv.iloc[i,j];c.text(j,i,f"{v:,.0f}",ha="center",va="center",color="white" if v>piv.values.max()*.55 else CHAR)
    c.set_title("03   Exposure by category and region ($K)",loc="left",fontweight="bold")
    e=fig.add_subplot(g[2,1]);cov=summary.groupby("evidence").baseline.sum().reindex(["Product","Category","Proxy","Estimated"]).fillna(0)
    e.barh(cov.index,cov.values/1e6,color=[TEAL,TEAL,"#AEA4A8","#9E7989"])
    e.set_xlabel("Baseline annual spend ($M)");e.set_title("04   Evidence coverage | what needs verification",loc="left",fontweight="bold")
    for i,v in enumerate(cov.values/1e6):e.text(v+.02,i,f"${v:.2f}M",va="center",fontsize=10)
    e.grid(axis="x",alpha=.17);e.set_xlim(0,max(cov.values/1e6)*1.20)
    fig.suptitle("2021–2025 historical analysis · 2026 proposal scenario · USD · see methodology for source and estimate labels",x=.01,ha="left",fontsize=10)
    fig.savefig(OUT/"portfolio_overview.png",dpi=160,bbox_inches="tight");plt.close(fig)
    # Small multiples: each group on its own comparable 100-index scale.
    fig,axs=plt.subplots(3,3,figsize=(15,10),layout="constrained",sharex=True,sharey=True)
    for ax,(name,r) in zip(axs.flat,cat.groupby("category",sort=False)):
        ax.plot(r.month,r.supplier_index,color=BUR,lw=2.2,label="Matched supplier")
        ax.plot(r.month,r.raw_index,color="#ACA2A7",ls=":",lw=1.3,label="Blended purchase")
        official=r.observation_status.eq("Published")
        ax.plot(r.loc[official,"month"],r.loc[official,"index"],color=TEAL,lw=2,label="Published PPI")
        if (~official).any():
            idx=np.flatnonzero(~official)[0]; segment=r.iloc[idx-1:]
            ax.plot(segment.month,segment["index"],color=TEAL,lw=2,ls="--",label="Screen proxy estimate")
            ax.axvspan(segment.month.iloc[0],segment.month.iloc[-1],color="#9E7989",alpha=.14)
        ax.set_title(name+" | "+r.evidence.iloc[0],loc="left",fontweight="bold")
        ax.grid(axis="y",alpha=.15);ax.xaxis.set_major_locator(mdates.YearLocator(2));ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.set_xlim(MONTHS[0],MONTHS[-1]);ax.tick_params(labelbottom=True)
    for ax in axs.flat[7:]:ax.axis("off")
    handles,labels=axs.flat[0].get_legend_handles_labels()
    from matplotlib.lines import Line2D
    axs.flat[7].legend(handles+[Line2D([0],[0],color=TEAL,ls="--",lw=2)],labels+["Screen proxy estimate"],loc="center",frameon=False,fontsize=13)
    axs.flat[8].text(.08,.65,"Base = Jan 2021 = 100\nGray = changed purchasing mix\nDashed green = estimated extension",fontsize=12,va="center",transform=axs.flat[8].transAxes)
    fig.suptitle("Market vs. matched-item supplier trend | seven purchasing groups",fontsize=21,fontweight="bold",color=BUR)
    fig.savefig(OUT/"category_trends.png",dpi=160,bbox_inches="tight");plt.close(fig)
    return {"quote":float(quote),"matched_gap":float(gap),"matched_net_gap":float(net),"coverage":float(coverage),"baseline":float(summary.baseline.sum()),"categories":7}

def report(summary,stats):
    pics=[]
    for x in ["portfolio_overview.png","category_trends.png"]:
        pics.append('data:image/png;base64,'+base64.b64encode((OUT/x).read_bytes()).decode())
    rows=summary.to_dict("records")
    data=json.dumps(rows)
    source_links="""<a href="https://fred.stlouisfed.org/series/PCU333415333415E">Unitary A/C</a> · <a href="https://fred.stlouisfed.org/series/PCU333415333415C">Furnaces</a> · <a href="https://fred.stlouisfed.org/series/WPU11470145">Commercial fans</a> · <a href="https://fred.stlouisfed.org/series/WPU1181">Environmental controls</a> · <a href="https://fred.stlouisfed.org/series/WPU107103">Metal windows</a> · <a href="https://fred.stlouisfed.org/series/PCU3323213323219">Screens</a> · <a href="https://fred.stlouisfed.org/series/WPU1071">Screen extension proxy</a>"""
    opts="".join(f"<option>{html.escape(r['category'])}</option>" for r in rows)
    trs="".join(f"<tr><td>{r['category']}</td><td>{r['evidence']}</td><td>{r['weighted_quote']:.2%}</td><td>{r['market_rate']:.2%}</td><td>${r['quote_increment']:,.0f}</td><td>{r['action']}</td></tr>" for r in rows)
    page=f"""<!doctype html><html lang="en"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Commodity & Cost Intelligence</title>
<style>body{{font-family:system-ui,sans-serif;background:{BG};color:{CHAR};margin:0}}main{{max-width:1300px;margin:auto;padding:28px}}h1{{font-size:42px;margin:10px 0}}h2{{color:{BUR}}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}}.card,.panel{{background:white;padding:20px;border:1px solid #e5dce0;border-radius:12px;margin:10px 0}}.card strong{{display:block;font-size:30px;color:{BUR}}}img{{width:100%;height:auto}}table{{width:100%;border-collapse:collapse}}td,th{{padding:10px;text-align:left;border-bottom:1px solid #e5dce0}}input{{width:100%;accent-color:{BUR}}}small{{color:#65565C}}.overflow{{overflow:auto}}</style>
<main><small>PROCUREMENT DECISION LAB / CASE 03</small><h1>Commodity & Cost Intelligence</h1><p>HVAC and windows & door products | Procurement simulation</p>
<div class="cards"><div class="card">Annual proposed increase<strong>${stats['quote']:,.0f}</strong></div><div class="card">Published match coverage<strong>{stats['coverage']:.1%}</strong>Share of baseline spend</div><div class="card">Above-market gap on matched categories<strong>${stats['matched_gap']:,.0f}</strong>Not realized savings</div></div>
<img src="{pics[0]}" alt="Multi-category annual quote exposure, benchmark differences, regional exposure and evidence coverage">
<section class="panel"><h2>Negotiation queue</h2><div class="overflow"><table><tr><th>Category</th><th>Evidence</th><th>Quote</th><th>Reference</th><th>Increment</th><th>Next action</th></tr>{trs}</table></div></section>
<section class="panel"><h2>Explore a counteroffer</h2><label>Category: <select id="cat">{opts}</select></label><p>Counteroffer rate: <b id="rateLabel">3%</b></p><input id="rate" type="range" min="-5" max="15" step=".1" value="3"><p>Demand vs 2025: <b id="volLabel">100%</b></p><input id="vol" type="range" min="75" max="125" step="1" value="100"><div class="cards"><div class="card">Incremental cost<strong id="neg"></strong></div><div class="card">Difference vs quoted increase<strong id="diff"></strong></div></div><p id="evidence"></p></section>
<img src="{pics[1]}" alt="Seven same-SKU price index trend charts with dashed screen estimates">
<section class="panel"><h2>Methodology & source quality</h2><p>Commercial transactions, suppliers and proposals are fictional. Monthly BLS producer price observations were sourced from FRED, 2021–2025, as retrieved December 22, 2026 (revised historical vintage). Screen data stops January 2025: the dashed line extends the last published level by broader metal doors/sash/trim index movement. Estimates are not published screen observations. Ventilation and thermostat references are broader proxies, not exact residential exhaust fan or thermostat prices. Only positive differences within published product/category-matched groups contribute to the headline gap; below-market proposals do not offset the amount to investigate. The net matched gap is retained in metrics.json. Fixed FY2025 unit volume is a planning assumption, not a demand forecast. Market price movement is not a supplier cost entitlement. No employer data.</p><p>{source_links}</p></section></main>
<script>const rows={data};const el=id=>document.getElementById(id),fmt=x=>new Intl.NumberFormat('en-US',{{style:'currency',currency:'USD',maximumFractionDigits:0}}).format(x);function calc(){{const d=rows.find(r=>r.category===el('cat').value),rate=+el('rate').value/100,vol=+el('vol').value/100;el('rateLabel').textContent=(rate*100).toFixed(1)+'%';el('volLabel').textContent=el('vol').value+'%';el('neg').textContent=fmt(d.baseline*rate*vol);el('diff').textContent=fmt((d.quote_increment-d.baseline*rate)*vol);el('evidence').textContent=d.evidence+': '+d.action;}}for(const id of ['cat','rate','vol'])el(id).addEventListener('input',calc);calc();</script></html>"""
    (OUT/"negotiation_report.html").write_text(page,encoding="utf-8")

def main():
    OUT.mkdir(exist_ok=True)
    products, raw=inputs();benchmark=build_benchmark(raw);tx,events=generate_transactions(products)
    cat,bridge,plan,summary=analyze(products,benchmark,tx)
    stats=charts(cat,bridge,plan,summary);report(summary,stats)
    for name,df in [("benchmark_with_status",benchmark),("category_monthly",cat),("spend_bridge",bridge),("quote_detail",plan),("negotiation_queue",summary)]:
        df.to_csv(OUT/(name+".csv"),index=False)
    tx.to_csv(DATA/"synthetic_invoice_lines.csv",index=False);events.to_csv(DATA/"contract_events.csv",index=False)
    stats["invoice_lines"]=len(tx)
    (OUT/"metrics.json").write_text(json.dumps(stats,indent=2))
    print(json.dumps(stats,indent=2)); return stats
if __name__=="__main__":main()
