let
    Source = Csv.Document(File.Contents("<DATA_FOLDER>/contract_fact.csv"),[Delimiter=",", Columns=10, Encoding=1252, QuoteStyle=QuoteStyle.None]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"line_id", type text}, {"qty", Int64.Type}, {"unit_cents", Int64.Type}, {"match_count", Int64.Type}, {"contract_cents", Int64.Type}, {"status", type text}, {"ordered_variance_cents", Int64.Type}, {"ordered_on", type date}, {"supplier_id", type text}, {"item_id", type text}})
in
    #"Changed Type"
