from pathlib import Path
import random,datetime,sqlite3,collections
import pandas as pd
import xlsxwriter
ROOT=Path(__file__).resolve().parent; random.seed(21); r=random.Random(21)
DATA=ROOT/'data';CHECK=ROOT/'checks'
DATA.mkdir(exist_ok=True);CHECK.mkdir(exist_ok=True)
regions=['North District','Coastal District','Central District','South District']
brands=['Hearthline','Crestway']
areas={
'Kitchen cabinets':('Cabinet',[('STD','Classic white',0,'Standard'),('UP1','Shaker oak',1,'Cabinet'),('UP2','Painted premium',1,'Cabinet')]),
'Owners bath cabinets':('Cabinet',[('STD','Classic white',0,'Standard'),('UP1','Shaker oak',1,'Cabinet'),('UP2','Painted premium',1,'Cabinet')]),
'Secondary bath cabinets':('Cabinet',[('STD','Classic white',0,'Standard'),('UP1','Shaker oak',1,'Cabinet'),('UP2','Painted premium',1,'Cabinet')]),
'Main level flooring':('Flooring',[('STD','Standard vinyl',0,'Standard'),('UP1','LVP warm oak',1,'LVP'),('UP2','LVP slate',1,'LVP')]),
'Kitchen countertop':('Countertop',[('STD','Laminate',0,'Standard'),('UP1','Granite upgrade',1,'Granite'),('UP2','Quartz upgrade',1,'Quartz'),('UP3','No countertop allowance',1,'No C-TOP')]),
'Bath tile':('Tile',[('STD','Standard ceramic',0,'Standard'),('UP1','Porcelain package',1,'Tile'),('UP2','Large-format tile',1,'Tile')]),
'Design palette':('Palette',[('STD','Neutral palette',0,'Standard'),('UP1','Warm palette',1,'Other'),('UP2','Coastal palette',1,'Other')])
}
rules=[];colors=[];by_area={}
for i,(area,(typ,opts)) in enumerate(areas.items(),1):
 by_area[area]=[]
 for code,desc,paid,cl in opts:
  key=f'OPT-{i:02d}-{code}';by_area[area].append((key,desc));rules.append((key,typ,cl,paid))
  if typ=='Flooring':colors.append((key,desc.split()[-1].title()))
comms=[]
for ri,region in enumerate(regions):
 for j in range(10):
  div=f'D{ri+1}{j//5+1}';ck=f'{div}-C{j+1:02d}'; comms.append((f'Operation {ri//2+1}',region,div,ck,f'{["Alder","Juniper","Willow","Cedar"][ri]} {["Grove","Creek","Ridge","Park","Landing","Hill","View","Point","Fields","Crossing"][j]}'))
sales=[];opts=[];models=[];flows=[];cid=0
start=datetime.date(2023,1,1);end=datetime.date(2025,12,31)
for op,reg,div,ck,cn in comms:
 flows.append((ck,r.randint(15,90)))
 for area,choices in by_area.items():
  model=r.choice(choices);models.append((ck,area,model[0]))
for i in range(8200):
 op,reg,div,ck,cn=comms[i%len(comms)];brand=brands[(i//len(comms))%2]
 rat=start+datetime.timedelta(days=r.randrange(1096));lot=f'{ck}-L{i+1:05d}';status='Sold' if r.random()>.025 else 'Cancelled'
 sales.append((lot,rat.isoformat(),op,reg,div,ck,cn,brand,status))
 for area,choices in by_area.items():
  premium=.24+(.10 if brand==brands[1] else 0)+.03*regions.index(reg)
  selected=r.choice(choices[1:]) if r.random()<premium else choices[0]
  # at least one revision on selected rows; future revision excluded by end-date.
  old=r.choice(choices)
  if r.random()<.11:
   cid+=1;opts.append((cid,lot,area,old[0],old[1],(rat-datetime.timedelta(days=2)).isoformat()))
  cid+=1;opts.append((cid,lot,area,selected[0],selected[1],rat.isoformat()))
  if i%200==0 and area=='Kitchen countertop':
   cid+=1;opts.append((cid,lot,area,choices[0][0],choices[0][1],'2026-01-10'))
tables={
'SalesSource':pd.DataFrame(sales,columns=['LotID','RatificationDate','Operation','Region','Division','CommunityKey','Community','Brand','Status']),
'OptionsSource':pd.DataFrame(opts,columns=['ChoiceID','LotID','Area','OptionCode','OptionDescription','ChangedOn']),
'ModelSource':pd.DataFrame(models,columns=['CommunityKey','Area','OptionCode']),
'LotFlowSource':pd.DataFrame(flows,columns=['CommunityKey','AvailableLots']),
'ClassificationRules':pd.DataFrame(rules,columns=['OptionCode','Type','UpgradeClass','PaidUpgrade']),
'ColorMap':pd.DataFrame(colors,columns=['OptionCode','Color']),
'ReportDates':pd.DataFrame([('Start','2023-01-01'),('End','2025-12-31')],columns=['Name','Value'])}
db=sqlite3.connect(ROOT/'take_rate_mirror.sqlite')
for name,df in tables.items():df.to_sql(name,db,if_exists='replace',index=False);df.to_csv(DATA/(name+'.csv'),index=False)
db.executescript((ROOT/'schema_and_reporting.sql').read_text()) if not db.execute("SELECT name FROM sqlite_master WHERE type='view' AND name='MainData1'").fetchone() else None
def q(x):return pd.read_sql_query(x,db)
# Independently verify distinct latest choice logic and denominators using Python.
main=q('select * from MainData1')
assert not main.duplicated(['LotID','Area']).any()
assert main.ChangedOn.le('2025-12-31').all()
live=tables['SalesSource'].query("Status=='Sold'").LotID
assert main.LotID.nunique()==len(live)
assert len(main)==len(live)*len(areas)
flags=['UpgradeFlag','GraniteFlag','QuartzFlag','LVPFlag','CabinetFlag','NoCTOPFlag','TileFlag']
assert main.groupby(['LotID','Type'])[flags].sum().le(1).all().all()
assert q('select sum(DICount) n from CommunityReport').iloc[0,0]==len(main)
assert q('select sum(DICount) n from RegionsReport').iloc[0,0]==len(main)
overall=q('select * from OverallUpgrades')
assert overall.UpgradeRate.between(0,1).all()
ind=main.groupby(['LotID','Brand','Type']).PaidUpgrade.max().groupby(['Brand','Type']).agg(['count','sum']).reset_index()
compare=overall.merge(ind,on=['Brand','Type']);assert compare.EligibleLots.eq(compare['count']).all() and compare.UpgradeLots.eq(compare['sum']).all()
for view in ['CommunityReport','RegionsReport','OverallUpgrades','RegionUpgradesSummary','CommunityUpgrades','OverallDICount']:
 q('select * from '+view).to_csv(CHECK/(view+'.csv'),index=False)
stats={'raw_options':len(opts),'lots':len(sales),'sold_lots':len(live),'classified_rows':len(main),'communities':len(comms),'regions':len(regions),
 'community_rows':len(q('select * from CommunityReport')),'region_rows':len(q('select * from RegionsReport')),'overall_groups':len(overall)}
import json
(CHECK/'VALIDATION.json').write_text(json.dumps(stats,indent=2))
(CHECK/'VALIDATION.txt').write_text('PASS: latest choice per lot/area; report cutoff; all sold lots represented; expected seven areas per eligible lot; unique lot/type flags; community and region DI total reconciliation; company upgrade rate bounds; independent distinct-lot upgrade totals.\n')
print(stats)
# Detailed workbook mirror, no original Excel objects copied. Cached report tables are replaceable by native query refresh.
wb=xlsxwriter.Workbook(ROOT/'Homebuyer_Upgrade_Take_Rates_Mirrored.xlsx')
navy='#24262B';burg='#70233D';gray='#F7F4F5'
title=wb.add_format({'bold':True,'font_size':18,'font_color':'white','bg_color':burg})
sub=wb.add_format({'italic':True,'font_color':navy,'font_size':10})
header=wb.add_format({'bold':True,'font_color':'white','bg_color':burg,'text_wrap':True})
pct=wb.add_format({'num_format':'0.0%'})
integer=wb.add_format({'num_format':'#,##0'})
def sheet_data(name,df,table=None,report=False):
 s=wb.add_worksheet(name);s.hide_gridlines(2);s.set_tab_color(burg if report else '#676B72')
 s.freeze_panes(1,2);s.set_default_row(15)
 for j,col in enumerate(df.columns):s.set_column(j,j,min(34,max(13,len(col)+2)),pct if 'Rate' in col or 'Share' in col else integer if col.endswith(('Count','Lots','Selections')) else None)
 # Header+body range used as structured table with unique safe name.
 s.add_table(0,0,len(df),len(df.columns)-1,{'name':table or 'T'+''.join(c for c in name if c.isalnum()),'columns':[{'header':str(c)} for c in df.columns],'style':'Table Style Medium 2'})
 data=df.where(pd.notna(df),None)
 for i,row in enumerate(data.itertuples(index=False,name=None),1):
  s.write_row(i,0,list(row))
 if report:
  for j,col in enumerate(df.columns):
   if 'Rate' in col or 'Share' in col:s.conditional_format(1,j,len(df),j,{'type':'data_bar','bar_color':burg})
 return s
def summary_sheet(name,view,category,measure):
 s=wb.add_worksheet(name);s.hide_gridlines(2);s.set_tab_color(burg)
 s.merge_range('A1:J2',name.replace('Pivot','| Take rates'),title)
 s.merge_range('A3:J3','2023–2025 • fictional portfolio model • Precomputed report; query setup activates the refresh path',sub)
 df=q('select * from '+view)
 s.write_row(4,0,list(df.columns),header);s.set_row(4,30);s.freeze_panes(5,2)
 for j,col in enumerate(df.columns):s.set_column(j,j,min(30,max(13,len(col)+2)),pct if 'Rate' in col or 'Share' in col else integer if col.endswith(('Count','Lots','Selections')) else None)
 for i,row in enumerate(df.itertuples(index=False,name=None),5):s.write_row(i,0,list(row))
 return s
# Six original presentation views, table summaries staged for eventual actual pivots.
for name,view in [('Community Pivot','CommunityReport'),('Region Pivot','RegionsReport'),('Company Pivot','OverallDICount'),('Community Upgrade Pivot','CommunityUpgrades'),('Region Upgrades Pivot','RegionUpgradesSummary'),('Company Upgrades Pivot','OverallUpgrades')]:
 summary_sheet(name,view,'','')
for name,view in [('CounterTops','CounterTops'),('MainData','MainData1'),('Community Report','CommunityReport'),('Regions Report','RegionsReport'),('Overall Upgrades','OverallUpgrades'),('LotFlows','LotFlows'),('Model Data','ClassifiedModelData'),('Region Upgrades Summary','RegionUpgradesSummary'),('Community Upgrades','CommunityUpgrades')]:
 sheet_data(name,q('select * from '+view),table='Preview'+''.join(c for c in name if c.isalnum()),report=True)
s=wb.add_worksheet('WS');s.hide_gridlines(2);s.merge_range('A1:J2','Report settings | Rules | Color mapping',title)
s.set_column('A:A',18);s.set_column('B:B',18);s.set_column('D:J',20)
s.add_table('A4:B6',{'name':'ReportDates','columns':[{'header':'Name'},{'header':'Value'}],'data':tables['ReportDates'].values.tolist()})
r=tables['ClassificationRules'];s.add_table(3,3,3+len(r),6,{'name':'ClassificationRules','columns':[{'header':c} for c in r.columns],'data':r.values.tolist()})
cl=tables['ColorMap'];s.add_table(3,8,3+len(cl),9,{'name':'ColorMap','columns':[{'header':c} for c in cl.columns],'data':cl.values.tolist()})
s.write('A9','Start and End included. Use YYYY-MM-DD. No live source connections.',sub)
for name,tab in [('Sales Source','SalesSource'),('Options Source','OptionsSource'),('Model Source','ModelSource'),('Lot Flow Source','LotFlowSource')]:sheet_data(name,tables[tab],table=tab)
wb.close();db.close()
