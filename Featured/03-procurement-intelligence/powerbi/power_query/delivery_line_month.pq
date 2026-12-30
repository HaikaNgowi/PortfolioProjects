let
    Source = Csv.Document(File.Contents("<DATA_FOLDER>/delivery_line_month.csv"),[Delimiter=",", Columns=10, Encoding=1252, QuoteStyle=QuoteStyle.None]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"period_id", type date}, {"line_id", type text}, {"supplier_id", type text}, {"original_due", type date}, {"revised_due", type date}, {"fulfilled_on", type date}, {"qty_received", Int64.Type}, {"qty", Int64.Type}, {"original_otif", Int64.Type}, {"revised_otif", Int64.Type}})
in
    #"Changed Type"
