let
 Source=Excel.CurrentWorkbook(){[Name="ClassificationRules"]}[Content],
 Typed=Table.TransformColumnTypes(Source,{{"OptionCode",type text},{"Type",type text},{"UpgradeClass",type text},{"PaidUpgrade",Int64.Type}})
in Typed
