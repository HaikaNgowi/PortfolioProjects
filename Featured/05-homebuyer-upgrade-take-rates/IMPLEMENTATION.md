# Implementation: homebuyer upgrade take rates

This independently implemented fictional replica contains the complete [SQL reporting views](schema_and_reporting.sql), all 23 [Power Query expressions](Power_Query_Model.m), [VBA setup/report refresh modules](TakeRateMirrorSetup.bas), and a separate [native date-driven ODBC audit](optional_native_sql/SQL_MainData_Audit.pq). No original corporate code, workbook, cached records or live connection is included.

## Named Power Query workflow

The [manifest](query_manifest.txt) maps these names to their individual M source. Dependencies make clear how lookup, filtering, deduplication and report aggregation differ.

| Query | Source / logic |
|---|---|
| [Rules](queries/01.pq) | Type the fictional classification mapping by option code, type, upgrade class and paid-upgrade flag. |
| [Start](queries/02.pq), [End](queries/03.pq) | Read report date parameters. |
| [Sales Eligible](queries/04.pq) | Filter sold lots by inclusive ratification dates. |
| [Current Options](queries/05.pq) | Apply end-date cutoff, sort by lot/area/latest date and descending choice ID, buffer and deduplicate lot-area. |
| [ClassifiedModelData](queries/06.pq) | Unique combination of community, area and model option. |
| [CounterTops](queries/07.pq) | Kitchen countertop lookup per lot from latest choices. |
| [Color](queries/08.pq) | Unique option-code lookup for colors. |
| [LotFlows](queries/09.pq) | Separate available-lot inventory by community. |
| [MainData1](queries/10.pq) | Join valid sales, current options, rules, model, color and countertop lookup; deterministic row ID and once-per-lot/type or class flags. |
| [Community Sales](queries/11.pq), [Regional Sales](queries/12.pq), [Overall Sales](queries/13.pq) | Distinct sold lots by reporting geography/brand. |
| [Community Totals](queries/14.pq), [Region Totals](queries/15.pq), [Overall Totals](queries/16.pq) | Eligible selections and distinct lots by brand/type and reporting geography. |
| [Overall DI Count](queries/17.pq) | Count selections and distinct choosing lots by brand/type/option. |
| [Community Report](queries/18.pq) | Community-level option grouping, flags, inventory and relevant denominators. |
| [Regions Report](queries/19.pq) | Regional and overall reporting counts, corresponding denominators and rates. |
| [Lot Type Audit](queries/20.pq) | Reduce to one lot/type row, taking maximum of each paid-upgrade indicator. |
| [Overall Upgrades](queries/21.pq), [Region Upgrades Summary](queries/22.pq), [Community Upgrades](queries/23.pq) | Sum once-per-lot/type audit flags and calculate rates across business reporting tiers. |

## Two complementary SQL interfaces

[SQL reporting views](schema_and_reporting.sql) provide a fully queryable alternate reproduction of the report tables in the supplied SQLite database. The [native audit SQL](optional_native_sql/MainData_Native_SQL.sql) uses ROW_NUMBER over lot/area revision order and again at lot/type and lot/type/upgrade-class, plus MAX() OVER to determine whether any selected item is a paid upgrade within a type. The [native audit M connection](optional_native_sql/SQL_MainData_Audit.pq) converts the selected reporting dates to typed ISO date literals and invokes that logic through a local read-only DSN. The SQL and workbook Power Query calculation paths are independent; the native audit does not feed the Power Query pipeline.

A row represents a classified active selection. DI share measures selection count divided by total selections. Option take rate is distinct choosing lots divided by eligible lots of that type. Upgrade rate is paid-upgrade lots divided by eligible lots for that type. Do not average displayed rates or count raw rows as unique lots. A lot may have multiple cabinet areas, so type and upgrade class must be deduplicated.

## Recreate and verify

The [workbook builder](build_workbook.py) generates fictional source records, initializes the SQLite reporting model, exports independent checks and writes the precomputed starter workbook. Use a scratch copy; for a clean model rebuild move the bundled demo SQLite file out of that scratch folder before running the builder, so current SQL view definitions are created from source. [make_queries.py](make_queries.py) writes the individual named M expressions and consolidated model. The original setup guide explains how to create a macro-enabled copy of the starter, use [VBA](TakeRateMirrorSetup.bas) to install all queries, load reports, create six native pivots and refresh date changes. The included workbook is still a macro-free static starter; use a permitted Windows Excel environment to recreate live queries and the optional SQL audit.

Under the default 2023–2025 reporting dates there are 55,846 classified rows and 7,978 distinct sold lots; six report totals and seven flags were independently verified. See [check outputs](checks/) and [native audit setup](optional_native_sql/README.md).
