let Source=#"Sales Eligible", Grouped=Table.Group(Source,{"CommunityKey","Brand"},{{"SalesLots",each List.Count(List.Distinct([LotID])),Int64.Type}}) in Grouped
