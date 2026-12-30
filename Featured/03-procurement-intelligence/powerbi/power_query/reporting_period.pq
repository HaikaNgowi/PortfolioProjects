let
    Source = Csv.Document(File.Contents("<DATA_FOLDER>/reporting_period.csv"),[Delimiter=",", Columns=3, Encoding=1252, QuoteStyle=QuoteStyle.None]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"period_id", type date}, {"month_start", type date}, {"next_start", type date}})
in
    #"Changed Type"
