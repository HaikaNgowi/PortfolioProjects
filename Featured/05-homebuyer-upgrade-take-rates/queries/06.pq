let Source=Excel.CurrentWorkbook(){[Name="ModelSource"]}[Content],
 Unique=Table.Distinct(Table.SelectColumns(Source,{"CommunityKey","Area","OptionCode"})),
 Flag=Table.AddColumn(Unique,"ModelMatch",each "Y",type text)
in Flag
