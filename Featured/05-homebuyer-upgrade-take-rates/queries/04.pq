let
 Source=Excel.CurrentWorkbook(){[Name="SalesSource"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"LotID",type text},{"RatificationDate",type date},{"Status",type text}}),
 Filtered=Table.SelectRows(Typed,each [Status]="Sold" and [RatificationDate]>=Start and [RatificationDate]<=End)
in Filtered
