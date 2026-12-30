# Homebuyer Upgrade Take Rates | Mirrored edition
This portfolio replica using newly generated fictional input records and independent implementations of the original report concepts. It does not contain the original file, live database connections, employer records, original macro, or any original pivot-cache records.

## What's included
- 8,200 fictional lots, 7,978 in the default sold-lot period, 4 regions, 40 communities, 2 brands, seven selection areas, and 63,867 raw option history records.
- 55,846 classified option rows after date filtering and latest-selection deduplication. MainData, countertop and model-home lookups, community/region/company reports and upgrade views, lot-flow availability, date inputs, classification and color mappings.
- Twenty sheets: the fourteen logical presentation/data/settings tabs from the original, plus additional safe source and audit/helper tabs. The workbook opens with full precomputed report tables and pivot-style summaries, not a tiny sample.
- 23 named Power Query expressions, preserving the original reporting layers and adding explicit sales eligibility, latest choice, and lot-type audit queries.
- Matching local SQL (SQLite database and SQL source), including ROW_NUMBER, effective cutoff filtering, region/community/overall joins and per-lot/type counts.
- A one-time Excel-native VBA setup module to add all queries and load report tables rather than manually pasting every M query. An optional macro creates native PivotTables and a refresh macro runs them again. All query sources stay inside the workbook.

## First review (no macro execution)
Open Homebuyer_Upgrade_Take_Rates_Mirrored.xlsx. Inspect the Community/Region/Company Pivot sheets, MainData and the WS settings tab. Dates are Jan 2023–Dec 2025. The summary sheets presently contain equivalent, validated static report outputs; they have not yet been converted to live native Excel PivotTables.

## Enable live queries (one-time, on Windows Excel)
1. Keep the original .xlsx unchanged. Save a **copy** in the same extracted folder as an Excel Macro-Enabled Workbook (.xlsm). Use the copy for the steps below.
2. Press Alt+F11, File → Import File, then choose TakeRateMirrorSetup.bas. If your Excel policy blocks VBA or files, do not bypass it; the formulas are also available separately in queries/ and Power_Query_Model.m.
3. Run InstallTakeRateQueries (Alt+F8). This creates the 23 queries using the local source tables. The folder picker is used if Excel opens the copy with a OneDrive URL. Inspect Data → Queries & Connections.
4. Run LoadMirrorReports. This connects the report sheets to the local Power Query outputs and replaces static preview tables only in the copy. This may take a few minutes. If a query fails, the macro reports the sheet name; the untouched .xlsx and SQL export checks remain available. Compare the number of MainData rows (55,846 for default dates) and the other checks.
5. Run CreateMirrorPivots to replace the six static pivot-style sheets with native PivotTables. Then RefreshTakeRateReport runs synchronous query and pivot refreshes. On the WS tab change dates, then run RefreshTakeRateReport and confirm results update. Selection pivots use counts and share of parent selections; upgrade pivots use the ratio of summed distinct eligible/upgrade counts, not an average of rates. Aggregating across unlike option types can count one lot multiple times; interpret within type.
6. Save the verified .xlsm copy. Never publish the original employer workbook. Do not change macro security settings if blocked.

**Verification:** SQLite, independent pandas checks, workbook ZIP integrity, and removal of original VBA/connections/cache were verified. On December 22, 2026, the user confirmed native Excel installation, report loading, PivotTables and date-change VBA refresh. The included `.xlsx` remains a static starter; the verified `.xlsm` is retained by the user pending handoff. The database-backed native SQL audit was successfully connected and loaded through a read-only SQLite ODBC DSN in Excel; see optional_native_sql/README.md. No original binary DataMashup or confidential source code was reused.

## Important business rules
- Sold lots are filtered by inclusive ratification dates. Canceled lots are excluded.
- Use the latest choice per lot/area through end date; ChoiceID deterministically breaks ties. Includes historical revisions and post-cutoff choices to test this.
- Each eligible lot has seven modeled selections. DI share (selection count / total selections) is intentionally separate from option lot rate (distinct lots choosing an option / distinct eligible lots in type).
- A kitchen countertop choice is joined onto all related selections, but granite/quartz/other class flags count once per lot/type/class. Any paid upgrade flag counts once per lot/type. Multiple cabinet areas can be chosen, so counting raw option rows would inflate the overall upgrade rate.
- Lot flows count available inventory separately from sold lots; model choices are matched by community, area and option code.
- The public-facing replica uses generalized categories and cleaned logic rather than reproducing actual employer data values or internal rules.
