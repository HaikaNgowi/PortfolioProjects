section Section1;

shared #"Rules" = let
 Source=Excel.CurrentWorkbook(){[Name="ClassificationRules"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"OptionCode",type text},{"Type",type text},{"UpgradeClass",type text},{"PaidUpgrade",Int64.Type}})
in Typed;

shared #"Start" = let Source=Excel.CurrentWorkbook(){[Name="ReportDates"]}[Content],
 Value=Date.From(Source{[Name="Start"]}[Value])
in Value;

shared #"End" = let Source=Excel.CurrentWorkbook(){[Name="ReportDates"]}[Content],
 Value=Date.From(Source{[Name="End"]}[Value])
in Value;

shared #"Sales Eligible" = let
 Source=Excel.CurrentWorkbook(){[Name="SalesSource"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"LotID",type text},{"RatificationDate",type date},{"Status",type text}}),
 Filtered=Table.SelectRows(Typed,each [Status]="Sold" and [RatificationDate]>=Start and [RatificationDate]<=End)
in Filtered;

shared #"Current Options" = let
 Source=Excel.CurrentWorkbook(){[Name="OptionsSource"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"ChoiceID",Int64.Type},{"LotID",type text},{"Area",type text},{"OptionCode",type text},{"OptionDescription",type text},{"ChangedOn",type date}}),
 Valid=Table.SelectRows(Typed,each [ChangedOn]<=End),
 // Stable latest decision; buffer sorted order before deduplication.
 Sorted=Table.Buffer(Table.Sort(Valid,{{"LotID",Order.Ascending},{"Area",Order.Ascending},{"ChangedOn",Order.Descending},{"ChoiceID",Order.Descending}})),
 Latest=Table.Distinct(Sorted,{"LotID","Area"})
in Latest;

shared #"ClassifiedModelData" = let Source=Excel.CurrentWorkbook(){[Name="ModelSource"]}[Content],
 Unique=Table.Distinct(Table.SelectColumns(Source,{"CommunityKey","Area","OptionCode"})),
 Flag=Table.AddColumn(Unique,"ModelMatch",each "Y",type text)
in Flag;

shared #"CounterTops" = let Source=#"Current Options", Filter=Table.SelectRows(Source,each [Area]="Kitchen countertop"),
 Result=Table.SelectColumns(Filter,{"LotID","OptionCode","OptionDescription","ChangedOn","ChoiceID"})
in Result;

shared #"Color" = let Source=Excel.CurrentWorkbook(){[Name="ColorMap"]}[Content], Unique=Table.Distinct(Source,{"OptionCode"}) in Unique;

shared #"LotFlows" = let Source=Excel.CurrentWorkbook(){[Name="LotFlowSource"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"CommunityKey",type text},{"AvailableLots",Int64.Type}}),
 Unique=Table.Distinct(Typed,{"CommunityKey"}) in Unique;

shared #"MainData1" = let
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
in Clean;

shared #"Community Sales" = let Source=#"Sales Eligible", Grouped=Table.Group(Source,{"CommunityKey","Brand"},{{"SalesLots",each List.Count(List.Distinct([LotID])),Int64.Type}}) in Grouped;

shared #"Regional Sales" = let Source=#"Sales Eligible", Grouped=Table.Group(Source,{"Region","Brand"},{{"SalesLots",each List.Count(List.Distinct([LotID])),Int64.Type}}) in Grouped;

shared #"Overall Sales" = let Source=#"Sales Eligible", Grouped=Table.Group(Source,{"Brand"},{{"SalesLots",each List.Count(List.Distinct([LotID])),Int64.Type}}) in Grouped;

shared #"Community Totals" = let Source=MainData1, Grouped=Table.Group(Source,{"CommunityKey","Brand","Type"},{{"TotalSelections",each Table.RowCount(_),Int64.Type},{"EligibleLots",each List.Count(List.Distinct([LotID])),Int64.Type}}) in Grouped;

shared #"Region Totals" = let Source=MainData1, Grouped=Table.Group(Source,{"Region","Brand","Type"},{{"TotalSelections",each Table.RowCount(_),Int64.Type},{"EligibleLots",each List.Count(List.Distinct([LotID])),Int64.Type}}) in Grouped;

shared #"Overall Totals" = let Source=MainData1, Grouped=Table.Group(Source,{"Brand","Type"},{{"TotalSelections",each Table.RowCount(_),Int64.Type},{"EligibleLots",each List.Count(List.Distinct([LotID])),Int64.Type}}) in Grouped;

shared #"Overall DI Count" = let Source=MainData1, Grouped=Table.Group(Source,{"Brand","Type","OptionCode","OptionDescription"},{{"DICount",each Table.RowCount(_),Int64.Type},{"ChoiceLots",each List.Count(List.Distinct([LotID])),Int64.Type}}) in Grouped;

shared #"Community Report" = let
 Source=MainData1,
 Grouped=Table.Group(Source,{"Operation","Region","Division","CommunityKey","Community","Brand","Type","OptionCode","OptionDescription","Color","ModelMatch"},{{"DICount",each Table.RowCount(_),Int64.Type},{"ChoiceLots",each List.Count(List.Distinct([LotID])),Int64.Type},{"GraniteCount",each List.Sum([GraniteFlag]),Int64.Type},{"QuartzCount",each List.Sum([QuartzFlag]),Int64.Type},{"LVPCount",each List.Sum([LVPFlag]),Int64.Type},{"CabinetCount",each List.Sum([CabinetFlag]),Int64.Type},{"NoCTOPCount",each List.Sum([NoCTOPFlag]),Int64.Type},{"TileCount",each List.Sum([TileFlag]),Int64.Type},{"UpgradeCount",each List.Sum([UpgradeFlag]),Int64.Type}}),
 JoinTotals=Table.NestedJoin(Grouped,{"CommunityKey","Brand","Type"},#"Community Totals",{"CommunityKey","Brand","Type"},"Totals",JoinKind.LeftOuter),
 ExpandTotals=Table.ExpandTableColumn(JoinTotals,"Totals",{"TotalSelections","EligibleLots"}),
 Share=Table.AddColumn(ExpandTotals,"SelectionShare",each if [TotalSelections]=0 then null else [DICount]/[TotalSelections],Percentage.Type),
 LotRate=Table.AddColumn(Share,"OptionLotRate",each if [EligibleLots]=0 then null else [ChoiceLots]/[EligibleLots],Percentage.Type),
 JoinSales=Table.NestedJoin(LotRate,{"CommunityKey","Brand"},#"Community Sales",{"CommunityKey","Brand"},"Sales",JoinKind.LeftOuter),
 ExpandSales=Table.ExpandTableColumn(JoinSales,"Sales",{"SalesLots"}),
 JoinFlows=Table.NestedJoin(ExpandSales,{"CommunityKey"},LotFlows,{"CommunityKey"},"Flow",JoinKind.LeftOuter),
 Final=Table.ExpandTableColumn(JoinFlows,"Flow",{"AvailableLots"})
in Final;

shared #"Regions Report" = let
 Source=MainData1,
 Grouped=Table.Group(Source,{"Region","Brand","Type","OptionCode","OptionDescription","Color"},{{"DICount",each Table.RowCount(_),Int64.Type},{"ChoiceLots",each List.Count(List.Distinct([LotID])),Int64.Type},{"GraniteCount",each List.Sum([GraniteFlag]),Int64.Type},{"QuartzCount",each List.Sum([QuartzFlag]),Int64.Type},{"LVPCount",each List.Sum([LVPFlag]),Int64.Type},{"CabinetCount",each List.Sum([CabinetFlag]),Int64.Type},{"NoCTOPCount",each List.Sum([NoCTOPFlag]),Int64.Type},{"TileCount",each List.Sum([TileFlag]),Int64.Type},{"UpgradeCount",each List.Sum([UpgradeFlag]),Int64.Type}}),
 JoinTotals=Table.NestedJoin(Grouped,{"Region","Brand","Type"},#"Region Totals",{"Region","Brand","Type"},"Totals",JoinKind.LeftOuter),
 ExpandTotals=Table.ExpandTableColumn(JoinTotals,"Totals",{"TotalSelections","EligibleLots"}),
 Share=Table.AddColumn(ExpandTotals,"SelectionShare",each if [TotalSelections]=0 then null else [DICount]/[TotalSelections],Percentage.Type),
 LotRate=Table.AddColumn(Share,"OptionLotRate",each if [EligibleLots]=0 then null else [ChoiceLots]/[EligibleLots],Percentage.Type),
 JoinSales=Table.NestedJoin(LotRate,{"Region","Brand"},#"Regional Sales",{"Region","Brand"},"Sales",JoinKind.LeftOuter),
 ExpandSales=Table.ExpandTableColumn(JoinSales,"Sales",{"SalesLots"}),
 JoinOverall=Table.NestedJoin(ExpandSales,{"Brand","Type"},#"Overall Totals",{"Brand","Type"},"Overall",JoinKind.LeftOuter),
 Overall=Table.ExpandTableColumn(JoinOverall,"Overall",{"TotalSelections"},{"OverallSelections"}),
 JoinDI=Table.NestedJoin(Overall,{"Brand","Type","OptionCode","OptionDescription"},#"Overall DI Count",{"Brand","Type","OptionCode","OptionDescription"},"DI",JoinKind.LeftOuter),
 DI=Table.ExpandTableColumn(JoinDI,"DI",{"DICount"},{"OverallDICount"}),
 Final=Table.AddColumn(DI,"OverallShare",each if [OverallSelections]=0 then null else [OverallDICount]/[OverallSelections],Percentage.Type)
in Final;

shared #"Lot Type Audit" = let Source=MainData1, Grouped=Table.Group(Source,{"LotID","Operation","Region","Division","CommunityKey","Community","Brand","Type"},{{"Upgrade",each List.Max([PaidUpgrade]),Int64.Type},{"Granite",each List.Max([GraniteFlag]),Int64.Type},{"Quartz",each List.Max([QuartzFlag]),Int64.Type},{"LVP",each List.Max([LVPFlag]),Int64.Type},{"Cabinet",each List.Max([CabinetFlag]),Int64.Type},{"NoCTOP",each List.Max([NoCTOPFlag]),Int64.Type},{"Tile",each List.Max([TileFlag]),Int64.Type}}) in Grouped;

shared #"Overall Upgrades" = let Source=#"Lot Type Audit", Grouped=Table.Group(Source,{"Brand","Type"},{{"EligibleLots",each Table.RowCount(_),Int64.Type},{"UpgradeLots",each List.Sum([Upgrade]),Int64.Type},{"GraniteLots",each List.Sum([Granite]),Int64.Type},{"QuartzLots",each List.Sum([Quartz]),Int64.Type},{"LVPLots",each List.Sum([LVP]),Int64.Type},{"CabinetLots",each List.Sum([Cabinet]),Int64.Type},{"NoCTOPLots",each List.Sum([NoCTOP]),Int64.Type},{"TileLots",each List.Sum([Tile]),Int64.Type}}),
 Rates=List.Accumulate({"Upgrade","Granite","Quartz","LVP","Cabinet","NoCTOP","Tile"},Grouped,(state,c)=>Table.AddColumn(state,c&"Rate",each if [EligibleLots]=0 then null else Record.Field(_,c&"Lots")/[EligibleLots],Percentage.Type))
in Rates;

shared #"Region Upgrades Summary" = let Source=#"Lot Type Audit", Grouped=Table.Group(Source,{"Region","Brand","Type"},{{"EligibleLots",each Table.RowCount(_),Int64.Type},{"UpgradeLots",each List.Sum([Upgrade]),Int64.Type},{"GraniteLots",each List.Sum([Granite]),Int64.Type},{"QuartzLots",each List.Sum([Quartz]),Int64.Type},{"LVPLots",each List.Sum([LVP]),Int64.Type},{"CabinetLots",each List.Sum([Cabinet]),Int64.Type},{"NoCTOPLots",each List.Sum([NoCTOP]),Int64.Type},{"TileLots",each List.Sum([Tile]),Int64.Type}}),
 Rates=List.Accumulate({"Upgrade","Granite","Quartz"},Grouped,(state,c)=>Table.AddColumn(state,c&"Rate",each if [EligibleLots]=0 then null else Record.Field(_,c&"Lots")/[EligibleLots],Percentage.Type))
in Rates;

shared #"Community Upgrades" = let Source=#"Lot Type Audit", Grouped=Table.Group(Source,{"Operation","Region","Division","CommunityKey","Community","Brand","Type"},{{"EligibleLots",each Table.RowCount(_),Int64.Type},{"UpgradeLots",each List.Sum([Upgrade]),Int64.Type},{"GraniteLots",each List.Sum([Granite]),Int64.Type},{"QuartzLots",each List.Sum([Quartz]),Int64.Type},{"LVPLots",each List.Sum([LVP]),Int64.Type},{"CabinetLots",each List.Sum([Cabinet]),Int64.Type},{"NoCTOPLots",each List.Sum([NoCTOP]),Int64.Type},{"TileLots",each List.Sum([Tile]),Int64.Type}}),
 Rates=List.Accumulate({"Upgrade"},Grouped,(state,c)=>Table.AddColumn(state,c&"Rate",each if [EligibleLots]=0 then null else Record.Field(_,c&"Lots")/[EligibleLots],Percentage.Type))
in Rates;