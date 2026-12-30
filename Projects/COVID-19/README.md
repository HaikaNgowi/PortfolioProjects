# COVID-19 | Reported Burden & Vaccination Reporting

**SQL Server · Public health reporting · Analytical SQL**

This project explores reported case and death counts, common-date geographic comparisons, reporting coverage and vaccine-administration trends. It is a reporting analysis, not a clinical estimate of individual risk.

### Analytical approach
- Stage country/territory-date observations and reject duplicate or invalid keys before joining. Exclude regional and income-group aggregate rows to prevent double counting.
- Evaluate cumulative cases per 100 residents, cumulative reported deaths per 100 reported cases and reported deaths per 100,000 residents. Zero/unknown denominators produce NULL; repeated infections can result in more than 100 cases per 100 residents.
- Aggregate continental deaths at a common cutoff date, with the exact matched population denominator and location counts. Do not substitute stale observations, or use the largest national count as a continental total. Use coverage counts to interpret incomplete snapshots.
- Show daily reported cases and deaths separately with reporting counts, retaining source corrections. The daily deaths/cases ratio is not an individual fatality measure.
- Accumulate vaccine doses by date and location with an explicit window frame before joining population. Doses are not unique people; multiple doses per resident are possible. The running sum is limited by missing reports and source coverage.

### Reproduce
The legacy query used separate deaths and vaccinations tables. Import the exact historical extract into an isolated SQL Server 2017+ database as `dbo.CovidDeath` (continent, location, date, population, total_cases, total_deaths, new_cases, new_deaths) and `dbo.CovidVaccinations` (location, date, new_vaccinations, total_vaccinations). Use ISO dates or native SQL date types. The current repository does not contain that extract, and its edition and redistribution rights have not been verified. A compatible public source may be obtained from the [Our World in Data COVID-19 data project](https://github.com/owid/covid-19-data); review its schema, provenance and licensing before use. Do not assume the latest available file matches the original time range.

Run [Coronavirus_Pandemic_Analysis.sql](Coronavirus_Pandemic_Analysis.sql), setting `@as_of` to a chosen date for a reproducible snapshot, `@period_start` for the historical reporting window and `@focus_location` for a country trend. The dates default to the first and latest dates in the imported country/territory records; the country trend defaults to United States. Set the focus to NULL for all-country trend data. Invalid numeric fields remain unknown; missing reports are not zero. Actual findings must be calculated from the imported data, so no historical results or charts are asserted here.

### Validation
Run `python validate_fixture.py` (standard library only). It checks the same analytical SELECT sections on nine fictional country/day observations and five vaccination reports in SQLite, including zero and missing denominators, partial continental coverage, weighted rate accuracy and vaccination observations without a matching population row. SQL Server-specific staging and execution still require testing on the actual extract.

### Result sets and interpretation

| Analysis | Result | Interpretation |
|---|---|---|
| Focus-country trend (or all countries) | Cumulative cases/deaths, population and three rates by date | Compare reported changes over a chosen window; use equal dates and review missing reports |
| Common-date ranking | Country cases per 100, cumulative death counts, deaths per 100,000 and rank columns | Compare total burden with population-normalized indicators; unknown values receive no rank |
| By continent | Summed cumulative deaths, weighted deaths per 100,000, denominator population, reporting counts | Not the maximum of a single nation's count; use matched records for the rate |
| Source-wide cumulative burden | All-available cases/deaths, matched cases/deaths ratio and coverage | Avoid summing overlapping regional aggregates; flag locations where reported deaths exceed cases |
| Daily and reporting-window totals | New cases/deaths with independent reporting counts and negative corrections retained | Reporting trend, not clinical risk; window sum can differ from cumulative source counts |
| Vaccination detail | New doses, running sum of reported doses, source cumulative dose total, two per-100 measures, number of reporting days | These are vaccine administrations, not unique people. The two totals need not match when the extract is incomplete or previously published totals change |

Each result is available from the same SQL session, suitable for local analysis or export to a visualization workflow. The reusable `#CountryMetrics` temporary table and vaccination CTE replace the legacy permanent view and duplicate CTE/temp-table versions without removing the reporting outputs. A missing country or date is not filled from an earlier snapshot, and all ratio denominators are guarded against zero. The source-wide ratio uses only locations with both nonnegative case/death counts, while the separate all-available totals preserve each reported measure. Inconsistent reported counts are flagged, not silently adjusted.

The restored sections increase the fixture suite to **38 assertions**, covering country ranking, focus-country trends, scope-wide matched vs unmatched totals, daily corrections, period totals and differences between accumulated daily doses and revised source cumulative doses.
