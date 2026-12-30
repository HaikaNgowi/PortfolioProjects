from pathlib import Path
import json
out=Path("queries");out.mkdir(exist_ok=True)
items={}
def add(n,s):items[n]=s.strip()+"\n"
add("Rules",'''let
 Source=Excel.CurrentWorkbook(){[Name="ClassificationRules"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"OptionCode",type text},{"Type",type text},{"UpgradeClass",type text},{"PaidUpgrade",Int64.Type}})
in Typed''')
for name,label in [('Start','Start'),('End','End')]:
 add(name,f'''let Source=Excel.CurrentWorkbook(){{[Name="ReportDates"]}}[Content],
 Value=Date.From(Source{{[Name="{label}"]}}[Value])
in Value''')
add("Sales Eligible",'''let
 Source=Excel.CurrentWorkbook(){[Name="SalesSource"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"LotID",type text},{"RatificationDate",type date},{"Status",type text}}),
 Filtered=Table.SelectRows(Typed,each [Status]="Sold" and [RatificationDate]>=Start and [RatificationDate]<=End)
in Filtered''')
add("Current Options",'''let
 Source=Excel.CurrentWorkbook(){[Name="OptionsSource"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"ChoiceID",Int64.Type},{"LotID",type text},{"Area",type text},{"OptionCode",type text},{"OptionDescription",type text},{"ChangedOn",type date}}),
 Valid=Table.SelectRows(Typed,each [ChangedOn]<=End),
 // Stable latest decision; buffer sorted order before deduplication.
 Sorted=Table.Buffer(Table.Sort(Valid,{{"LotID",Order.Ascending},{"Area",Order.Ascending},{"ChangedOn",Order.Descending},{"ChoiceID",Order.Descending}})),
 Latest=Table.Distinct(Sorted,{"LotID","Area"})
in Latest''')
add("ClassifiedModelData",'''let Source=Excel.CurrentWorkbook(){[Name="ModelSource"]}[Content],
 Unique=Table.Distinct(Table.SelectColumns(Source,{"CommunityKey","Area","OptionCode"})),
 Flag=Table.AddColumn(Unique,"ModelMatch",each "Y",type text)
in Flag''')
add("CounterTops",'''let Source=#"Current Options", Filter=Table.SelectRows(Source,each [Area]="Kitchen countertop"),
 Result=Table.SelectColumns(Filter,{"LotID","OptionCode","OptionDescription","ChangedOn","ChoiceID"})
in Result''')
add("Color",'''let Source=Excel.CurrentWorkbook(){[Name="ColorMap"]}[Content], Unique=Table.Distinct(Source,{"OptionCode"}) in Unique''')
add("LotFlows",'''let Source=Excel.CurrentWorkbook(){[Name="LotFlowSource"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"CommunityKey",type text},{"AvailableLots",Int64.Type}}),
 Unique=Table.Distinct(Typed,{"CommunityKey"}) in Unique''')
add("MainData1",'''let
 Source=#"Current Options",
 SalesJoin=Table.NestedJoin(Source,{"LotID"},#"Sales Eligible",{"LotID"},"Sales",JoinKind.Inner),
 Sales=Table.ExpandTableColumn(SalesJoin,"Sales",{"RatificationDate","Operation","Region","Division","CommunityKey","Community","Brand"}),
 RuleJoin=Table.NestedJoin(Sales,{"OptionCode"},Rules,{"OptionCode"},"Rule",JoinKind.Inner),
 Classified=Table.ExpandTableColumn(RuleJoin,"Rule",{"Type","UpgradeClass","PaidUpgrade"}),
 ModelJoin=Table.NestedJoin(Classified,{"CommunityKey","Area","OptionCode"},ClassifiedModelData,{"CommunityKey","Area","OptionCode"},"Model",JoinKind.LeftOuter),
 Model=Table.ReplaceValue(Table.ExpandTableColumn(ModelJoin,"Model",{"ModelMatch"}),null,"N",Replacer.ReplaceValue,{"ModelMatch"}),
 ColorJoin=Table.NestedJoin(Model,{"OptionCode"},Color,{"OptionCode"},"Color Lookup",JoinKind.LeftOuter),
 WithColor=Table.ReplaceValue(Table.ExpandTableColumn(ColorJoin,"Color Lookup",{"Color"}),null,"",Replacer.ReplaceValue,{"Color"}),
 CTJoin=Table.NestedJoin(WithColor,{"LotID"},CounterTops,{"LotID"},"CT",JoinKind.LeftOuter),
 WithCT=Table.ExpandTableColumn(CTJoin,"CT",{"OptionDescription"},{"CounterTop"}),
 // Deterministic row IDs and per-lot/category first rows prevent duplicate upgrade counts.
 Sorted=Table.Buffer(Table.Sort(WithCT,{{"LotID",Order.Ascending},{"Type",Order.Ascending},{"Area",Order.Ascending},{"ChoiceID",Order.Ascending}})),
 Indexed=Table.Buffer(Table.AddIndexColumn(Sorted,"RowID",1,1,Int64.Type)),
 FirstType=Table.Group(Indexed,{"LotID","Type"},{{"FirstTypeRowID",each List.Min([RowID]),Int64.Type},{"AnyTypeUpgrade",each List.Max([PaidUpgrade]),Int64.Type}}),
 FirstClass=Table.Group(Indexed,{"LotID","Type","UpgradeClass"},{{"FirstClassRowID",each List.Min([RowID]),Int64.Type}}),
 TypeJoin=Table.NestedJoin(Indexed,{"LotID","Type"},FirstType,{"LotID","Type"},"TypeAudit",JoinKind.LeftOuter),
 TypeExpand=Table.ExpandTableColumn(TypeJoin,"TypeAudit",{"FirstTypeRowID","AnyTypeUpgrade"}),
 ClassJoin=Table.NestedJoin(TypeExpand,{"LotID","Type","UpgradeClass"},FirstClass,{"LotID","Type","UpgradeClass"},"ClassAudit",JoinKind.LeftOuter),
 ClassExpand=Table.ExpandTableColumn(ClassJoin,"ClassAudit",{"FirstClassRowID"}),
 DI=Table.AddColumn(ClassExpand,"DIFlag",each 1,Int64.Type),
 Upgrade=Table.AddColumn(DI,"UpgradeFlag",each if [RowID]=[FirstTypeRowID] and [AnyTypeUpgrade]=1 then 1 else 0,Int64.Type),
 FlagNames={{"Granite","GraniteFlag"},{"Quartz","QuartzFlag"},{"LVP","LVPFlag"},{"Cabinet","CabinetFlag"},{"No C-TOP","NoCTOPFlag"},{"Tile","TileFlag"}},
 Flags=List.Accumulate(FlagNames,Upgrade,(state,pair)=>Table.AddColumn(state,pair{1},(row)=>if row[RowID]=row[FirstClassRowID] and row[PaidUpgrade]=1 and row[UpgradeClass]=pair{0} then 1 else 0,Int64.Type)),
 Clean=Table.RemoveColumns(Flags,{"RowID","FirstTypeRowID","FirstClassRowID","AnyTypeUpgrade"})
in Clean''')
def mlist(xs):return "{"+",".join(json.dumps(x) for x in xs)+"}"
def aggregate(n,source,keys,metrics):
 add(n, f'''let Source={source}, Grouped=Table.Group(Source,{mlist(keys)},{{{",".join(metrics)}}}) in Grouped''')
for name,keys in [('Community Sales',['CommunityKey','Brand']),('Regional Sales',['Region','Brand']),('Overall Sales',['Brand'])]:
 aggregate(name,'#"Sales Eligible"',keys,['{"SalesLots",each List.Count(List.Distinct([LotID])),Int64.Type}'])
for name,keys in [('Community Totals',['CommunityKey','Brand','Type']),('Region Totals',['Region','Brand','Type']),('Overall Totals',['Brand','Type'])]:
 aggregate(name,'MainData1',keys,['{"TotalSelections",each Table.RowCount(_),Int64.Type}','{"EligibleLots",each List.Count(List.Distinct([LotID])),Int64.Type}'])
aggregate("Overall DI Count",'MainData1',['Brand','Type','OptionCode','OptionDescription'],['{"DICount",each Table.RowCount(_),Int64.Type}','{"ChoiceLots",each List.Count(List.Distinct([LotID])),Int64.Type}'])
counts=['{"DICount",each Table.RowCount(_),Int64.Type}','{"ChoiceLots",each List.Count(List.Distinct([LotID])),Int64.Type}']+[f'{{"{c}Count",each List.Sum([{c}Flag]),Int64.Type}}' for c in ['Granite','Quartz','LVP','Cabinet','NoCTOP','Tile','Upgrade']]
def report(name,keys,total,totalkeys,sales,saleskeys,community=False):
 steps=[f'Source=MainData1',f'Grouped=Table.Group(Source,{mlist(keys)},{{{",".join(counts)}}})',f'JoinTotals=Table.NestedJoin(Grouped,{mlist(totalkeys)},#"{total}",{mlist(totalkeys)},"Totals",JoinKind.LeftOuter)',
 'ExpandTotals=Table.ExpandTableColumn(JoinTotals,"Totals",{"TotalSelections","EligibleLots"})',
 'Share=Table.AddColumn(ExpandTotals,"SelectionShare",each if [TotalSelections]=0 then null else [DICount]/[TotalSelections],Percentage.Type)',
 'LotRate=Table.AddColumn(Share,"OptionLotRate",each if [EligibleLots]=0 then null else [ChoiceLots]/[EligibleLots],Percentage.Type)',
 f'JoinSales=Table.NestedJoin(LotRate,{mlist(saleskeys)},#"{sales}",{mlist(saleskeys)},"Sales",JoinKind.LeftOuter)',
 'ExpandSales=Table.ExpandTableColumn(JoinSales,"Sales",{"SalesLots"})']
 if community:
  steps+=['JoinFlows=Table.NestedJoin(ExpandSales,{"CommunityKey"},LotFlows,{"CommunityKey"},"Flow",JoinKind.LeftOuter)','Final=Table.ExpandTableColumn(JoinFlows,"Flow",{"AvailableLots"})']
 else:
  steps+=['JoinOverall=Table.NestedJoin(ExpandSales,{"Brand","Type"},#"Overall Totals",{"Brand","Type"},"Overall",JoinKind.LeftOuter)',
   'Overall=Table.ExpandTableColumn(JoinOverall,"Overall",{"TotalSelections"},{"OverallSelections"})',
   'JoinDI=Table.NestedJoin(Overall,{"Brand","Type","OptionCode","OptionDescription"},#"Overall DI Count",{"Brand","Type","OptionCode","OptionDescription"},"DI",JoinKind.LeftOuter)',
   'DI=Table.ExpandTableColumn(JoinDI,"DI",{"DICount"},{"OverallDICount"})',
   'Final=Table.AddColumn(DI,"OverallShare",each if [OverallSelections]=0 then null else [OverallDICount]/[OverallSelections],Percentage.Type)']
 add(name,'let\n '+',\n '.join(steps)+'\nin Final')
report('Community Report',['Operation','Region','Division','CommunityKey','Community','Brand','Type','OptionCode','OptionDescription','Color','ModelMatch'],'Community Totals',['CommunityKey','Brand','Type'],'Community Sales',['CommunityKey','Brand'],True)
report('Regions Report',['Region','Brand','Type','OptionCode','OptionDescription','Color'],'Region Totals',['Region','Brand','Type'],'Regional Sales',['Region','Brand'])
metrics=['{"Upgrade",each List.Max([PaidUpgrade]),Int64.Type}']+[f'{{"{c}",each List.Max([{c}Flag]),Int64.Type}}' for c in ['Granite','Quartz','LVP','Cabinet','NoCTOP','Tile']]
aggregate("Lot Type Audit","MainData1",['LotID','Operation','Region','Division','CommunityKey','Community','Brand','Type'],metrics)
metrics=['{"EligibleLots",each Table.RowCount(_),Int64.Type}','{"UpgradeLots",each List.Sum([Upgrade]),Int64.Type}']+[f'{{"{c}Lots",each List.Sum([{c}]),Int64.Type}}' for c in ['Granite','Quartz','LVP','Cabinet','NoCTOP','Tile']]
for name,keys,rates in [('Overall Upgrades',['Brand','Type'],['Upgrade','Granite','Quartz','LVP','Cabinet','NoCTOP','Tile']),('Region Upgrades Summary',['Region','Brand','Type'],['Upgrade','Granite','Quartz']),('Community Upgrades',['Operation','Region','Division','CommunityKey','Community','Brand','Type'],['Upgrade'])]:
 add(name,f'''let Source=#"Lot Type Audit", Grouped=Table.Group(Source,{mlist(keys)},{{{",".join(metrics)}}}),
 Rates=List.Accumulate({mlist(rates)},Grouped,(state,c)=>Table.AddColumn(state,c&"Rate",each if [EligibleLots]=0 then null else Record.Field(_,c&"Lots")/[EligibleLots],Percentage.Type))
in Rates''')
# Explicit names and dependency order; queries reference only local structured Excel tables.
manifest=[]
for idx,(name,formula) in enumerate(items.items(),1):
 path=f'{idx:02d}.pq';(out/path).write_text(formula,encoding='ascii')
 manifest.append(f'{name}|{path}')
Path('query_manifest.txt').write_bytes(('\r\n'.join(manifest)+'\r\n').encode('ascii'))
print(len(items),'query definitions rebuilt.')
