let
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
in Final
