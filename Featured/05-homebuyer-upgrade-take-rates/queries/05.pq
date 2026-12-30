let
 Source=Excel.CurrentWorkbook(){[Name="OptionsSource"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"ChoiceID",Int64.Type},{"LotID",type text},{"Area",type text},{"OptionCode",type text},{"OptionDescription",type text},{"ChangedOn",type date}}),
 Valid=Table.SelectRows(Typed,each [ChangedOn]<=End),
 // Stable latest decision; buffer sorted order before deduplication.
 Sorted=Table.Buffer(Table.Sort(Valid,{{"LotID",Order.Ascending},{"Area",Order.Ascending},{"ChangedOn",Order.Descending},{"ChoiceID",Order.Descending}})),
 Latest=Table.Distinct(Sorted,{"LotID","Area"})
in Latest
