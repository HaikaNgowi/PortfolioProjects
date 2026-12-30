let Source=Excel.CurrentWorkbook(){[Name="ReportDates"]}[Content],
 Value=Date.From(Source{[Name="End"]}[Value])
in Value
