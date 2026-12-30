let
    Source = Csv.Document(File.Contents("<DATA_FOLDER>/fact_settled_cost.csv"),[Delimiter=",", Columns=10, Encoding=1252, QuoteStyle=QuoteStyle.None]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"lot_id", type text}, {"scope_key", type text}, {"settlement_date", type date}, {"settlement_year", Int64.Type}, {"component", type text}, {"estimated_spend", type number}, {"posted_spend", type number}, {"variance", type number}, {"posting_count", Int64.Type}, {"cost_status", type text}})
in
    #"Changed Type"
