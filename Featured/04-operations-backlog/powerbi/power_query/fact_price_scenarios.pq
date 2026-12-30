let
    Source = Csv.Document(File.Contents("<DATA_FOLDER>/fact_price_scenarios.csv"),[Delimiter=",", Columns=23, Encoding=1252, QuoteStyle=QuoteStyle.None]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"scenario_id", Int64.Type}, {"scenario", type text}, {"lot_id", type text}, {"option_id", type text}, {"scope_key", type text}, {"region", type text}, {"sku", type text}, {"part_name", type text}, {"unit", type text}, {"forecast_order_date", type date}, {"effective_on", type date}, {"forecast_qty", Int64.Type}, {"current_supplier", type text}, {"quoted_supplier", type text}, {"scenario_supplier", type text}, {"decision", type text}, {"current_unit_cost", type number}, {"quoted_unit_cost", type text}, {"scenario_unit_cost", type number}, {"unit_cost_change", Int64.Type}, {"baseline_cost", type number}, {"scenario_cost", type number}, {"savings", Int64.Type}})
in
    #"Changed Type"
