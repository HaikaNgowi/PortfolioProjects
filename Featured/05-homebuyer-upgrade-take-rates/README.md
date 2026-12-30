# Homebuyer Upgrade Take Rates

**Business question:** Which upgrades do buyers choose, and how do take rates vary by community and region?

A fictional replica of an Excel reporting architecture uses 8,200 lots, latest-selection deduplication and differentiated selection/lot denominators. The verified native workbook has 23 Power Query report transformations, six PivotTables, VBA refresh and a separate live SQL audit against local SQLite. The native SQL audit does not feed the existing Power Query pipeline; it independently validates it.

The default reporting window contains 55,846 classified option rows and 7,978 distinct sold lots. All seven upgrade flags reconciled row-by-row against the SQL audit after type normalization.

- [Native SQL query](optional_native_sql/MainData_Native_SQL.sql) · [SQL ODBC connection](optional_native_sql/SQL_MainData_Audit.pq)
- [Power Query model](Power_Query_Model.m) · [Query manifest](query_manifest.txt) · [VBA module](TakeRateMirrorSetup.bas)
- [Setup guide](START_HERE.md) · [SQL audit setup](optional_native_sql/README.md) · [Validation](checks/VALIDATION.txt)

The bundled .xlsx is a reproducible starter; the final verified .xlsm is not included. No employer records or live corporate connections are included.
