let
    Dates = Excel.CurrentWorkbook(){[Name="ReportDates"]}[Content],
    StartDate = Date.ToText(Date.From(Dates{[Name="Start"]}[Value]), "yyyy-MM-dd"),
    EndDate = Date.ToText(Date.From(Dates{[Name="End"]}[Value]), "yyyy-MM-dd"),
    Source = Odbc.Query("dsn=TakeRatePortfolio;", "WITH sales_lots AS (
SELECT * FROM SalesSource WHERE Status='Sold' AND RatificationDate BETWEEN
 '" & StartDate & "' AND '" & EndDate & "'
), ranked AS (
 SELECT o.*, ROW_NUMBER() OVER (PARTITION BY LotID,Area ORDER BY ChangedOn DESC,ChoiceID DESC) rn
 FROM OptionsSource o
 WHERE ChangedOn <= '" & EndDate & "'
), current_options AS (
SELECT * FROM ranked WHERE rn=1
), CounterTops AS (
SELECT LotID, OptionCode, OptionDescription, ChangedOn, ChoiceID
FROM current_options WHERE Area='Kitchen countertop'
), ClassifiedModelData AS (
SELECT DISTINCT CommunityKey, Area, OptionCode, 'Y' AS ModelMatch FROM ModelSource
), j AS (
SELECT l.LotID, l.RatificationDate, l.Operation, l.Region, l.Division, l.CommunityKey,
 l.Community, l.Brand, o.Area, o.OptionCode, o.OptionDescription, o.ChangedOn,o.ChoiceID,
 r.Type, r.UpgradeClass,r.PaidUpgrade,coalesce(c.Color,'') AS Color,
 coalesce(m.ModelMatch,'N') AS ModelMatch,ct.OptionDescription AS CounterTop,
 ROW_NUMBER() OVER (PARTITION BY l.LotID,r.Type ORDER BY o.Area,o.ChoiceID) AS FirstTypeRow,
 ROW_NUMBER() OVER (PARTITION BY l.LotID,r.Type,r.UpgradeClass ORDER BY o.Area,o.ChoiceID) AS FirstClassRow,
 MAX(r.PaidUpgrade) OVER(PARTITION BY l.LotID,r.Type) AS AnyTypeUpgrade
FROM sales_lots l
JOIN current_options o USING(LotID)
JOIN ClassificationRules r USING(OptionCode)
LEFT JOIN ColorMap c USING(OptionCode)
LEFT JOIN ClassifiedModelData m ON l.CommunityKey=m.CommunityKey AND o.Area=m.Area AND o.OptionCode=m.OptionCode
LEFT JOIN CounterTops ct ON l.LotID=ct.LotID
)
SELECT *,1 AS DIFlag, CASE WHEN FirstTypeRow=1 AND AnyTypeUpgrade=1 THEN 1 ELSE 0 END AS UpgradeFlag,
 CASE WHEN FirstClassRow=1 AND PaidUpgrade=1 AND UpgradeClass='Granite' THEN 1 ELSE 0 END AS GraniteFlag,
 CASE WHEN FirstClassRow=1 AND PaidUpgrade=1 AND UpgradeClass='Quartz' THEN 1 ELSE 0 END AS QuartzFlag,
 CASE WHEN FirstClassRow=1 AND PaidUpgrade=1 AND UpgradeClass='LVP' THEN 1 ELSE 0 END AS LVPFlag,
 CASE WHEN FirstClassRow=1 AND PaidUpgrade=1 AND UpgradeClass='Cabinet' THEN 1 ELSE 0 END AS CabinetFlag,
 CASE WHEN FirstClassRow=1 AND PaidUpgrade=1 AND UpgradeClass='No C-TOP' THEN 1 ELSE 0 END AS NoCTOPFlag,
 CASE WHEN FirstClassRow=1 AND PaidUpgrade=1 AND UpgradeClass='Tile' THEN 1 ELSE 0 END AS TileFlag
FROM j")
in
    Source
