"""Generate a standalone fictional warranty example and a static dashboard.
No employer records, amounts, vendor names, or workflow configuration are used.
"""
from pathlib import Path
import json, zipfile, math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon
from matplotlib.colors import LinearSegmentedColormap, Normalize
import matplotlib.ticker as mticker
import shapefile

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"; OUT=ROOT/"outputs"; DATA.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
rng=np.random.default_rng(627104)
states=['AZ','CO','GA','MN','NC','OH','OR','TX','VA','WA']
markets={s:[f'{s}-A',f'{s}-B'] for s in states}
state_weights=np.array([.07,.08,.11,.08,.12,.10,.07,.15,.12,.10])
months=pd.date_range('2024-01-01','2025-12-01',freq='MS')
phases={
 'HVAC':(['Air handler','Thermostat','Ductwork'],[.4,.3,.3],1450,.58),
 'Plumbing':(['Supply line','Drain assembly','Water heater'],[.4,.35,.25],1150,.47),
 'Exterior finish':(['Siding repair','Exterior trim','Sealant'],[.45,.35,.20],940,.55),
 'Electrical':(['Outlet / switch','Panel circuit','Lighting'],[.45,.25,.30],720,.42),
 'Drywall':(['Wall patch','Ceiling finish','Joint repair'],[.5,.25,.25],610,.24),
 'Windows & doors':(['Window hardware','Patio door','Weather seal'],[.4,.4,.2],1050,.67),
 'Landscaping':(['Grading adjustment','Drainage repair','Sod repair'],[.4,.35,.25],860,.25),
 'Flooring':(['Floor repair','Transition strip','Tile repair'],[.4,.3,.3],790,.54),
 'Concrete':(['Surface repair','Walkway repair','Slab repair'],[.5,.3,.2],1030,.38)}
phase_names=list(phases)
phase_weights=np.array([.18,.17,.12,.12,.12,.10,.08,.06,.05])
homes=[]; claims=[]
for mi,m in enumerate(months):
 n=int(118+25*np.sin((mi%12-2)*math.pi/6)+mi*1.5+rng.integers(-12,13))
 for j in range(n):
  state=rng.choice(states,p=state_weights);market=rng.choice(markets[state]); hid=f'H{len(homes)+1:05}'
  settled=m+pd.Timedelta(days=int(rng.integers(0,28)))
  homes.append((hid,settled,state,market))
  # Independently generated cohort warranty claim count. Some homes have no claims.
  for k in range(int(rng.poisson(.98 + .14*(state in ['TX','GA'])+.12*(mi>=16)))):
   ph=rng.choice(phase_names,p=phase_weights);items,weights,mean,material_share=phases[ph]
   item=rng.choice(items,p=weights)
   cost_cents=max(2500,int(round(float(rng.gamma(2.4,mean/2.4))*100)))
   share=float(np.clip(rng.normal(material_share,.08),.05,.95))
   mat=int(round(cost_cents*share));lab=cost_cents-mat
   claim_date=settled+pd.Timedelta(days=int(rng.integers(1,91)))
   claims.append((f'W{len(claims)+1:06}',hid,claim_date,ph,item,mat,lab,cost_cents))
h=pd.DataFrame(homes,columns=['home_id','settlement_date','state','market'])
c=pd.DataFrame(claims,columns=['claim_id','home_id','claim_date','phase','item','material_cents','labor_cents','total_cents'])
h.to_csv(DATA/'homes.csv',index=False,date_format='%Y-%m-%d');c.to_csv(DATA/'warranty_claims.csv',index=False,date_format='%Y-%m-%d')
j=c.merge(h,validate='many_to_one',on='home_id')
j['settlement_month']=j.settlement_date.dt.to_period('M').dt.to_timestamp()
h['settlement_month']=h.settlement_date.dt.to_period('M').dt.to_timestamp()
monthly=h.groupby('settlement_month').size().rename('homes').to_frame().join(j.groupby('settlement_month').total_cents.sum()).fillna(0)
monthly['spend']=monthly.total_cents/100
phase=j.groupby('phase').total_cents.sum().sort_values(ascending=False)
item=j.groupby('item').total_cents.sum().sort_values(ascending=False)
by_state=h.groupby('state').size().rename('homes').to_frame().join(j.groupby('state').total_cents.sum()).fillna(0)
by_state['cost_per_home']=by_state.total_cents/by_state.homes/100
total=int(c.total_cents.sum()); material=int(c.material_cents.sum());labor=int(c.labor_cents.sum())
total25=int(j.loc[j.settlement_date.dt.year==2025,'total_cents'].sum())
checks={
 'unique homes':h.home_id.is_unique,'unique claims':c.claim_id.is_unique,'every claim matches one home':len(j)==len(c),'cost components reconcile':bool(((c.material_cents+c.labor_cents)==c.total_cents).all()),'all claims within 90 days':bool((j.claim_date-j.settlement_date).dt.days.between(1,90).all()),'monthly spend reconciles':int(monthly.total_cents.sum())==total,'phase spend reconciles':int(phase.sum())==total,'item spend reconciles':int(item.sum())==total,'state spend reconciles':int(by_state.total_cents.sum())==total,'all homes retained in denominator':int(monthly.homes.sum())==len(h),'components reconcile to total':material+labor==total}
assert all(checks.values()),checks
metrics={'homes':len(h),'claims':len(c),'markets':int(h.market.nunique()),'states':len(by_state),'total_spend':total/100,'2025_cohort_spend':total25/100,'avg_spend_per_home':total/(100*len(h)),'material_share':material/total,'labor_share':labor/total,'top_phases':[{'phase':str(k),'spend':int(v)/100} for k,v in phase.head(3).items()],'top3_phase_share':int(phase.head(3).sum())/total,'top_item':str(item.index[0]),'top_item_spend':int(item.iloc[0])/100,'top10_item_share':int(item.head(10).sum())/total,'checks_passed':len(checks)}
(OUT/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
(OUT/'VALIDATION.txt').write_text('\n'.join(f'PASS: {k}' for k in checks)+'\n')
monthly.to_csv(OUT/'monthly_cohort_summary.csv');phase.rename('spend_cents').to_csv(OUT/'phase_summary.csv');by_state.to_csv(OUT/'state_summary.csv')
# Dashboard recreation follows the structure of the original visual, with new data and an explicitly static presentation.
PURPLE='#4D148C';VIOLET='#7641C7';PALE='#BDA0DE';BG='#F4F1F7';INK='#272331';GRAY='#7B7482';BORDER='#E1DCE8'
plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':INK,'xtick.color':GRAY,'ytick.color':GRAY,'font.size':10})
fig=plt.figure(figsize=(16,9),dpi=150,facecolor=BG)
def rect(x,y,w,h,color='white',edge=BORDER,r=.004):
 fig.add_artist(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',facecolor=color,edgecolor=edge,linewidth=.7,transform=fig.transFigure,zorder=0))
def tx(x,y,t,**kw):
 fig.text(x,y,t,transform=fig.transFigure,color=kw.pop('color',INK),**kw)
rect(.01,.887,.98,.101,PURPLE,PURPLE,0)
tx(.025,.949,'Warranty Spend Analytics',fontsize=25,weight='bold',color='white',va='center')
tx(.025,.911,'Illustrative U.S. homebuilding data  |  90-day warranty spend by settlement cohort',fontsize=11,color='white',va='center')
tx(.968,.952,'2024–2025',fontsize=15,weight='bold',color='white',ha='right')
tx(.968,.915,'FICTIONAL RECORDS',fontsize=10,color='#E4D7F6',ha='right',weight='bold')
cards=[('Total warranty spend',f'${total/1e8:.2f}M'),('2025 cohort spend',f'${total25/1e8:.2f}M'),('Markets',f'{metrics["markets"]}'),('Settled homes',f'{len(h):,}'),('Average spend / home',f'${metrics["avg_spend_per_home"]:,.0f}')]
for k,(label,value) in enumerate(cards):
 x=.015+k*.195;rect(x,.775,.185,.096)
 tx(x+.0925,.842,label,fontsize=10,ha='center',weight='bold',color=GRAY)
 tx(x+.0925,.800,value,fontsize=21,ha='center',weight='bold',color=PURPLE)
tx(.023,.752,'Scope: All sample markets · All phases',fontsize=10,color=GRAY)
tx(.978,.752,'Static portfolio view · Completed 90-day cohorts',fontsize=10,color=GRAY,ha='right')
def panel(x,y,w,h,title,plot):
 rect(x,y,w,h);tx(x+.012,y+h-.034,title,fontsize=14,weight='bold')
 return fig.add_axes(plot,facecolor='white')
ax=panel(.015,.405,.425,.328,'Monthly Spend vs. Settled Homes',[.055,.46,.353,.232])
x=np.arange(len(monthly));ax.plot(x,monthly.spend/1000,color=PURPLE,lw=2.5,marker='o',ms=3,label='Warranty spend');ax.set_ylim(bottom=0);ax.yaxis.set_major_formatter(mticker.StrMethodFormatter('${x:,.0f}K'));ax.set_xticks(x[::3],monthly.index.strftime('%b %y')[::3],rotation=35,ha='right',fontsize=8);ax.grid(axis='y',alpha=.25)
a2=ax.twinx();a2.plot(x,monthly.homes,color='#9E9B9D',lw=2,marker='o',ms=3,label='Settled homes');a2.set_ylim(bottom=0);a2.spines['top'].set_visible(False);a2.tick_params(labelsize=9);a2.set_ylabel('Homes',fontsize=9)
ax.legend([ax.lines[0],a2.lines[0]],['Warranty spend','Settled homes'],loc='lower center',bbox_to_anchor=(.49,.035),fontsize=9,frameon=False,ncol=2)
ax=panel(.449,.405,.224,.328,'Spend by Category',[.466,.455,.19,.242])
wedges,labels,pct_labels=ax.pie([material,labor],colors=[PURPLE,PALE],startangle=90,counterclock=False,wedgeprops={'width':.31,'edgecolor':'white'},autopct=lambda p:f'{p:.1f}%',pctdistance=.83,textprops={'fontsize':9},)
pct_labels[0].set_color('white');pct_labels[1].set_color(INK)
ax.text(0,0,'Cost mix',ha='center',va='center',fontsize=11,weight='bold',color=GRAY);ax.legend(['Material','Labor'],loc='lower center',bbox_to_anchor=(.5,-.19),frameon=False,ncol=2,fontsize=9)
ax=panel(.682,.405,.303,.328,'Spend per Home by State',[.699,.452,.271,.232])
mapzip=DATA/'cb_2024_us_state_20m.zip'
with zipfile.ZipFile(mapzip) as z:
 import io
 stem='cb_2024_us_state_20m'
 r=shapefile.Reader(shp=io.BytesIO(z.read(stem+'.shp')),shx=io.BytesIO(z.read(stem+'.shx')),dbf=io.BytesIO(z.read(stem+'.dbf')))
 cmap=LinearSegmentedColormap.from_list('v',['#DCD0EE','#7641C7','#3A0E65'])
 norm=Normalize(vmin=by_state.cost_per_home.min(),vmax=by_state.cost_per_home.max())
 for sr in r.iterShapeRecords():
  st=sr.record.as_dict()['STUSPS']
  if st in ['AK','HI','PR','VI','GU','MP','AS']:continue
  pts=sr.shape.points;indices=list(sr.shape.parts)+[len(pts)]
  col=cmap(norm(by_state.loc[st,'cost_per_home'])) if st in by_state.index else '#E8E5EC'
  for s,e in zip(indices,indices[1:]):ax.add_patch(Polygon(pts[s:e],closed=True,facecolor=col,edgecolor='white',linewidth=.55))
ax.set_xlim(-125,-66);ax.set_ylim(24,50);ax.set_aspect(1.2);ax.axis('off')
sm=plt.cm.ScalarMappable(cmap=cmap,norm=norm);cbar=fig.colorbar(sm,ax=ax,orientation='horizontal',fraction=.075,pad=.025,aspect=30);cbar.ax.xaxis.set_major_formatter(mticker.StrMethodFormatter('${x:,.0f}'));cbar.ax.tick_params(labelsize=8);cbar.outline.set_visible(False)
ax=panel(.015,.052,.425,.342,'Spend by Phase',[.161,.092,.248,.255])
ph=phase.sort_values()/1e5;ax.barh(ph.index,ph.values,color=VIOLET,height=.63);ax.set_xlim(0,max(ph)*1.19);ax.xaxis.set_major_formatter(mticker.StrMethodFormatter('${x:,.0f}K'));ax.tick_params(axis='y',labelsize=10,length=0);ax.grid(axis='x',alpha=.20);ax.spines['left'].set_visible(False)
for i,v in enumerate(ph):ax.text(v+max(ph)*.018,i,f'${v:,.0f}K',va='center',fontsize=9)
ax=panel(.449,.052,.536,.342,'Top 10 Spend Drivers  |  Pareto',[.490,.155,.445,.185])
it=item.head(10);ax.bar(range(10),it.values/1e5,color=VIOLET,width=.67);ax.yaxis.set_major_formatter(mticker.StrMethodFormatter('${x:,.0f}K'));ax.set_xticks(range(10),[str(v).replace(' repair','\nrepair').replace(' adjustment','\nadjustment') for v in it.index],rotation=28,ha='right',fontsize=8);ax.grid(axis='y',alpha=.22);ax.set_ylim(bottom=0)
b=ax.twinx();b.plot(range(10),it.cumsum()/total*100,color='#57515C',lw=2,marker='o',ms=3);b.set_ylim(0,100);b.yaxis.set_major_formatter(mticker.PercentFormatter());b.spines['top'].set_visible(False);b.tick_params(labelsize=9);b.set_ylabel('Cumulative share of all spend',fontsize=8)
tx(.015,.020,'Fictional records only. Settlement cohort attribution; each claim observed within 90 days after settlement. No actual employer costs or savings.',fontsize=9,color=GRAY)
tx(.985,.020,'State outlines: U.S. Census Bureau',fontsize=9,color=GRAY,ha='right')
fig.savefig(OUT/'warranty_dashboard.png',dpi=150,facecolor=BG);plt.close(fig)
print(json.dumps(metrics,indent=2))
