-- Local SQLite mirror; all source rows are fictional.
-- source tables are generated and imported by build_workbook.py.
CREATE VIEW sales_lots AS
SELECT * FROM SalesSource WHERE Status='Sold' AND RatificationDate BETWEEN
 (SELECT Value FROM ReportDates WHERE Name='Start') AND (SELECT Value FROM ReportDates WHERE Name='End');
CREATE VIEW current_options AS
WITH ranked AS (
 SELECT o.*, ROW_NUMBER() OVER (PARTITION BY LotID,Area ORDER BY ChangedOn DESC,ChoiceID DESC) rn
 FROM OptionsSource o
 WHERE ChangedOn <= (SELECT Value FROM ReportDates WHERE Name='End')
)
SELECT * FROM ranked WHERE rn=1;
CREATE VIEW CounterTops AS
SELECT LotID, OptionCode, OptionDescription, ChangedOn, ChoiceID
FROM current_options WHERE Area='Kitchen countertop';
CREATE VIEW ClassifiedModelData AS
SELECT DISTINCT CommunityKey, Area, OptionCode, 'Y' AS ModelMatch FROM ModelSource;
CREATE VIEW MainData1 AS
WITH j AS (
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
FROM j;
CREATE VIEW LotTypeAudit AS
SELECT LotID,Operation,Region,Division,CommunityKey,Community,Brand,Type,
 MAX(PaidUpgrade) AS Upgrade, MAX(GraniteFlag) Granite,MAX(QuartzFlag) Quartz,MAX(LVPFlag) LVP,MAX(CabinetFlag) Cabinet,MAX(NoCTOPFlag) NoCTOP,MAX(TileFlag) Tile
FROM MainData1 GROUP BY LotID,Operation,Region,Division,CommunityKey,Community,Brand,Type;
CREATE VIEW CommunitySales AS SELECT CommunityKey,Brand,COUNT(DISTINCT LotID) SalesLots FROM sales_lots GROUP BY CommunityKey,Brand;
CREATE VIEW RegionalSales AS SELECT Region,Brand,COUNT(DISTINCT LotID) SalesLots FROM sales_lots GROUP BY Region,Brand;
CREATE VIEW OverallSales AS SELECT Brand,COUNT(DISTINCT LotID) SalesLots FROM sales_lots GROUP BY Brand;
CREATE VIEW CommunityTotals AS SELECT CommunityKey,Brand,Type,COUNT(*) TotalSelections,COUNT(DISTINCT LotID) EligibleLots FROM MainData1 GROUP BY CommunityKey,Brand,Type;
CREATE VIEW RegionTotals AS SELECT Region,Brand,Type,COUNT(*) TotalSelections,COUNT(DISTINCT LotID) EligibleLots FROM MainData1 GROUP BY Region,Brand,Type;
CREATE VIEW OverallTotals AS SELECT Brand,Type,COUNT(*) TotalSelections,COUNT(DISTINCT LotID) EligibleLots FROM MainData1 GROUP BY Brand,Type;
CREATE VIEW OverallDICount AS SELECT Brand,Type,OptionCode,OptionDescription,COUNT(*) DICount,COUNT(DISTINCT LotID) ChoiceLots FROM MainData1 GROUP BY Brand,Type,OptionCode,OptionDescription;
CREATE VIEW LotFlows AS SELECT CommunityKey,AvailableLots FROM LotFlowSource;
CREATE VIEW CommunityReport AS
WITH d AS (SELECT Operation,Region,Division,CommunityKey,Community,Brand,Type,OptionCode,OptionDescription,Color,ModelMatch,COUNT(*) DICount,COUNT(DISTINCT LotID) ChoiceLots,SUM(GraniteFlag) GraniteCount,SUM(QuartzFlag) QuartzCount,SUM(LVPFlag) LVPCount,SUM(CabinetFlag) CabinetCount,SUM(NoCTOPFlag) NoCTOPCount,SUM(TileFlag) TileCount,SUM(UpgradeFlag) UpgradeCount FROM MainData1 GROUP BY Operation,Region,Division,CommunityKey,Community,Brand,Type,OptionCode,OptionDescription,Color,ModelMatch)
SELECT d.*,t.TotalSelections,t.EligibleLots,1.0*d.DICount/t.TotalSelections SelectionShare,1.0*d.ChoiceLots/t.EligibleLots OptionLotRate,s.SalesLots,f.AvailableLots
FROM d JOIN CommunityTotals t USING(CommunityKey,Brand,Type) JOIN CommunitySales s USING(CommunityKey,Brand) LEFT JOIN LotFlows f USING(CommunityKey);
CREATE VIEW RegionsReport AS
WITH d AS (SELECT Region,Brand,Type,OptionCode,OptionDescription,Color,COUNT(*) DICount,COUNT(DISTINCT LotID) ChoiceLots,SUM(GraniteFlag) GraniteCount,SUM(QuartzFlag) QuartzCount,SUM(LVPFlag) LVPCount,SUM(CabinetFlag) CabinetCount,SUM(NoCTOPFlag) NoCTOPCount,SUM(TileFlag) TileCount,SUM(UpgradeFlag) UpgradeCount FROM MainData1 GROUP BY Region,Brand,Type,OptionCode,OptionDescription,Color)
SELECT d.*,t.TotalSelections,t.EligibleLots,1.0*d.DICount/t.TotalSelections SelectionShare,1.0*d.ChoiceLots/t.EligibleLots OptionLotRate,s.SalesLots,ot.TotalSelections OverallSelections,od.DICount OverallDICount,1.0*od.DICount/ot.TotalSelections OverallShare
FROM d JOIN RegionTotals t USING(Region,Brand,Type) JOIN RegionalSales s USING(Region,Brand) JOIN OverallTotals ot USING(Brand,Type) JOIN OverallDICount od USING(Brand,Type,OptionCode,OptionDescription);
CREATE VIEW OverallUpgrades AS
SELECT Brand,Type,COUNT(*) EligibleLots,SUM(Upgrade) UpgradeLots,SUM(Granite) GraniteLots,SUM(Quartz) QuartzLots,SUM(LVP) LVPLots,SUM(Cabinet) CabinetLots,SUM(NoCTOP) NoCTOPLots,SUM(Tile) TileLots,1.0*SUM(Upgrade)/COUNT(*) UpgradeRate,1.0*SUM(Granite)/COUNT(*) GraniteRate,1.0*SUM(Quartz)/COUNT(*) QuartzRate,1.0*SUM(LVP)/COUNT(*) LVPRate,1.0*SUM(Cabinet)/COUNT(*) CabinetRate,1.0*SUM(NoCTOP)/COUNT(*) NoCTOPRate,1.0*SUM(Tile)/COUNT(*) TileRate FROM LotTypeAudit GROUP BY Brand,Type;
CREATE VIEW RegionUpgradesSummary AS
SELECT Region,Brand,Type,COUNT(*) EligibleLots,SUM(Upgrade) UpgradeLots,SUM(Granite) GraniteLots,SUM(Quartz) QuartzLots,SUM(LVP) LVPLots,SUM(Cabinet) CabinetLots,SUM(NoCTOP) NoCTOPLots,SUM(Tile) TileLots,1.0*SUM(Upgrade)/COUNT(*) UpgradeRate,1.0*SUM(Granite)/COUNT(*) GraniteRate,1.0*SUM(Quartz)/COUNT(*) QuartzRate FROM LotTypeAudit GROUP BY Region,Brand,Type;
CREATE VIEW CommunityUpgrades AS
SELECT Operation,Region,Division,CommunityKey,Community,Brand,Type,COUNT(*) EligibleLots,SUM(Upgrade) UpgradeLots,1.0*SUM(Upgrade)/COUNT(*) UpgradeRate,SUM(Granite) GraniteLots,SUM(Quartz) QuartzLots,SUM(LVP) LVPLots,SUM(Cabinet) CabinetLots,SUM(NoCTOP) NoCTOPLots,SUM(Tile) TileLots FROM LotTypeAudit GROUP BY Operation,Region,Division,CommunityKey,Community,Brand,Type;
