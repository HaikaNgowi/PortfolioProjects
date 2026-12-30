let
    Source = Csv.Document(File.Contents("<DATA_FOLDER>/supplier_rankings.csv"),[Delimiter=",", Columns=23, Encoding=1252, QuoteStyle=QuoteStyle.None]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"period_id", type date}, {"supplier_id", type text}, {"supplier_name", type text}, {"months_observed", Int64.Type}, {"due_3m", Int64.Type}, {"otif_3m", Int64.Type}, {"due_prior_3m", Int64.Type}, {"otif_prior_3m", Int64.Type}, {"prior_months_observed", Int64.Type}, {"priced_3m", Int64.Type}, {"ordered_3m", Int64.Type}, {"above_contract_3m_cents", Int64.Type}, {"benchmark_3m_cents", Int64.Type}, {"received_spend_3m_cents", Int64.Type}, {"otif_3m_rate", type number}, {"above_contract_3m_ratio", type number}, {"contract_coverage_3m", Int64.Type}, {"otif_change_vs_prior_3m", type number}, {"delivery_risk_rank", Int64.Type}, {"price_risk_rank", Int64.Type}, {"spend_exposure_rank", Int64.Type}, {"delivery_rank_status", type text}, {"price_rank_status", type text}})
in
    #"Changed Type"
