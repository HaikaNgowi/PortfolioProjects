let
    Source = Csv.Document(File.Contents("<DATA_FOLDER>/fact_install_readiness.csv"),[Delimiter=",", Columns=20, Encoding=1252, QuoteStyle=QuoteStyle.None]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"priority_order", Int64.Type}, {"work_id", type text}, {"lot_id", type text}, {"scope_key", type text}, {"sku", type text}, {"part_name", type text}, {"work_area", type text}, {"option_name", type text}, {"unit", type text}, {"report_date", type date}, {"scheduled_date", type date}, {"schedule_week", type date}, {"planned_qty", Int64.Type}, {"received_qty", Int64.Type}, {"installed_qty", Int64.Type}, {"open_qty", Int64.Type}, {"material_on_hand_qty", Int64.Type}, {"due_status", type text}, {"material_status", type text}, {"open_estimate", type number}})
in
    #"Changed Type"
