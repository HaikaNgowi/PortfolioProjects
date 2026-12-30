let
    Source = Csv.Document(File.Contents("<DATA_FOLDER>/receipt_fact.csv"),[Delimiter=",", Columns=12, Encoding=1252, QuoteStyle=QuoteStyle.None]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"receipt_id", type text}, {"line_id", type text}, {"received_on", type date}, {"supplier_id", type text}, {"item_id", type text}, {"qty", Int64.Type}, {"unit_cents", Int64.Type}, {"spend_cents", Int64.Type}, {"category", type text}, {"uom", type text}, {"ordered_on", type date}, {"original_due", type date}})
in
    #"Changed Type"
