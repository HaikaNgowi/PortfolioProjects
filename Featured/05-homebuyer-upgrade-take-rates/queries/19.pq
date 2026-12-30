let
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
in Final
