let Source=Excel.CurrentWorkbook(){[Name="ColorMap"]}[Content], Unique=Table.Distinct(Source,{"OptionCode"}) in Unique
