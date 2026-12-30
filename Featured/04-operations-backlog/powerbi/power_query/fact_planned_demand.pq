let
    Source = Csv.Document(File.Contents("<DATA_FOLDER>/fact_planned_demand.csv"),[Delimiter=",", Columns=11, Encoding=1252, QuoteStyle=QuoteStyle.None]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"option_id", type text}, {"lot_id", type text}, {"scope_key", type text}, {"sku", type text}, {"part_name", type text}, {"work_area", type text}, {"option_name", type text}, {"unit", type text}, {"planned_start", type date}, {"planned_qty", Int64.Type}, {"planned_estimate", type number}})
in
    #"Changed Type"
