let Source=Excel.CurrentWorkbook(){[Name="LotFlowSource"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"CommunityKey",type text},{"AvailableLots",Int64.Type}}),
 Unique=Table.Distinct(Typed,{"CommunityKey"}) in Unique
