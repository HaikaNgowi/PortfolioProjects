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
The legacy query used separate deaths and vaccinations tables. Import the exact historical extract into an isolated SQL Server 2017+ database as `dbo.CovidDeath` (continent, location, date, population, total_cases, total_deaths, new_cases, new_deaths) and `dbo.CovidVaccinations` (location, date, new_vaccinations). Use ISO dates or native SQL date types. The current repository does not contain that extract, and its edition and redistribution rights have not been verified. A compatible public source may be obtained from the [Our World in Data COVID-19 data project](https://github.com/owid/covid-19-data); review its schema, provenance and licensing before use. Do not assume the latest available file matches the original time range.

Run [Coronavirus_Pandemic_Analysis.sql](Coronavirus_Pandemic_Analysis.sql), setting `@as_of` to a chosen date for a reproducible snapshot. It defaults to the latest date present in the imported country/territory records. Invalid numeric fields remain unknown; missing reports are not zero. Actual findings must be calculated from the imported data, so no historical results or charts are asserted here.

### Validation
Run `python validate_fixture.py` (standard library only). It checks the same analytical SELECT sections on seven fictional country/day observations and five vaccination reports in SQLite, including zero and missing denominators, partial continental coverage, weighted rate accuracy and vaccination observations without a matching population row. SQL Server-specific staging and execution still require testing on the actual extract.
