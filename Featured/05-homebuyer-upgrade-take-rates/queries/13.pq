let Source=#"Sales Eligible", Grouped=Table.Group(Source,{"Brand"},{{"SalesLots",each List.Count(List.Distinct([LotID])),Int64.Type}}) in Grouped
