let
    Source = Csv.Document(File.Contents("<DATA_FOLDER>/dim_lot.csv"),[Delimiter=",", Columns=12, Encoding=1252, QuoteStyle=QuoteStyle.None]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"lot_id", type text}, {"community", type text}, {"market", type text}, {"state", type text}, {"region", type text}, {"market_type", type text}, {"sale_type", type text}, {"contract_date", type date}, {"planned_start", type date}, {"actual_start", type date}, {"settlement_date", type date}, {"lot_status", type text}})
in
    #"Changed Type"
