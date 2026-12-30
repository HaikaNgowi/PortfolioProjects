let Source=Excel.CurrentWorkbook(){[Name="ReportDates"]}[Content],
 Value=Date.From(Source{[Name="Start"]}[Value])
in Value
