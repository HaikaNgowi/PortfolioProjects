let Source=#"Current Options", Filter=Table.SelectRows(Source,each [Area]="Kitchen countertop"),
 Result=Table.SelectColumns(Filter,{"LotID","OptionCode","OptionDescription","ChangedOn","ChoiceID"})
in Result
