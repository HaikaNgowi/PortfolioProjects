/*
COVID-19 | reported burden and vaccination reporting
SQL Server 2017+; run in an isolated database with dbo.CovidDeath
and dbo.CovidVaccinations. Read-only source tables, session-local staging.
*/
SET NOCOUNT ON;
DROP TABLE IF EXISTS #CountryDay;
DROP TABLE IF EXISTS #VaccinationDay;
DROP TABLE IF EXISTS #CountryMetrics;

-- Country/territory rows only; excludes continent and income-group aggregates.
-- A blank continent does not identify a country row.
SELECT TRIM(continent) AS continent, NULLIF(TRIM(location),'') AS location,
       TRY_CONVERT(date, NULLIF(TRIM(CONVERT(nvarchar(100), [date], 23)),''), 23) AS report_date,
       TRY_CONVERT(decimal(28,4), NULLIF(TRIM(CONVERT(nvarchar(100), population)),'')) AS population,
       TRY_CONVERT(decimal(28,4), NULLIF(TRIM(CONVERT(nvarchar(100), total_cases)),'')) AS total_cases,
       TRY_CONVERT(decimal(28,4), NULLIF(TRIM(CONVERT(nvarchar(100), total_deaths)),'')) AS total_deaths,
       TRY_CONVERT(decimal(28,4), NULLIF(TRIM(CONVERT(nvarchar(100), new_cases)),'')) AS new_cases,
       TRY_CONVERT(decimal(28,4), NULLIF(TRIM(CONVERT(nvarchar(100), new_deaths)),'')) AS new_deaths
INTO #CountryDay
FROM dbo.CovidDeath
WHERE NULLIF(TRIM(continent),'') IS NOT NULL;

IF EXISTS (
    SELECT location, report_date FROM #CountryDay
    GROUP BY location, report_date
    HAVING location IS NULL OR report_date IS NULL OR COUNT(*) > 1
)
    THROW 50001, 'Country/date key is invalid or duplicated; review source before analysis.', 1;

IF EXISTS (
    SELECT location FROM #CountryDay
    GROUP BY location HAVING COUNT(DISTINCT continent) > 1
)
    THROW 50003, 'A location maps to multiple continents; reconcile geographic keys before aggregation.', 1;

-- Vaccination reporting series is staged independently so missing death rows
-- cannot remove valid vaccination observations before the rolling calculation.
SELECT NULLIF(TRIM(location),'') AS location,
       TRY_CONVERT(date, NULLIF(TRIM(CONVERT(nvarchar(100), [date], 23)),''), 23) AS report_date,
       TRY_CONVERT(decimal(28,4), NULLIF(TRIM(CONVERT(nvarchar(100), new_vaccinations)),'')) AS new_doses,
       TRY_CONVERT(decimal(28,4), NULLIF(TRIM(CONVERT(nvarchar(100), total_vaccinations)),'')) AS reported_total_doses
INTO #VaccinationDay
FROM dbo.CovidVaccinations v
WHERE EXISTS (
    SELECT 1 FROM #CountryDay d WHERE d.location = TRIM(v.location)
);
IF EXISTS (
    SELECT location, report_date FROM #VaccinationDay
    GROUP BY location, report_date
    HAVING location IS NULL OR report_date IS NULL OR COUNT(*) > 1
)
    THROW 50002, 'Vaccination country/date key is invalid or duplicated.', 1;

-- Reproducibility: set a literal source date here when comparing snapshots.
-- Default is the latest date present in the staged source, NOT today's date.
DECLARE @as_of date = (SELECT MAX(report_date) FROM #CountryDay);

-- Set a reporting window for historical daily analysis and the focus country.
-- NULL focus location returns the long-format trend for every country/territory.
DECLARE @period_start date = (SELECT MIN(report_date) FROM #CountryDay);
DECLARE @focus_location nvarchar(255) = N'United States';

-- 1. Compute reusable country-day metrics and inspect their movement over time.
-- The original United States example is parameterized rather than hardcoded
-- as a wildcard that could accidentally select other locations.
-- A case is a reported episode, not a unique infected person; cumulative cases
-- per 100 can exceed 100. The deaths/cases ratio is not individual risk.
-- BEGIN METRIC LOGIC
SELECT continent, location, report_date, population, total_cases, total_deaths,
       CASE WHEN population > 0 AND total_cases >= 0
            THEN 100.0 * total_cases / NULLIF(population,0) END AS reported_cases_per_100,
       CASE WHEN total_cases > 0 AND total_deaths >= 0
            THEN 100.0 * total_deaths / NULLIF(total_cases,0) END AS reported_deaths_per_100_cases,
       CASE WHEN population > 0 AND total_deaths >= 0
            THEN 100000.0 * total_deaths / NULLIF(population,0) END AS reported_deaths_per_100k
INTO #CountryMetrics
FROM #CountryDay;
-- END METRIC LOGIC

-- BEGIN TREND LOGIC
SELECT continent, location, report_date, population, total_cases, total_deaths,
       reported_cases_per_100, reported_deaths_per_100_cases, reported_deaths_per_100k
FROM #CountryMetrics
WHERE report_date >= @period_start AND report_date <= @as_of
  AND (@focus_location IS NULL OR location = @focus_location)
ORDER BY location, report_date;
-- END TREND LOGIC

-- 2. Which locations rank highest by reported cases relative to population
-- and by cumulative reported deaths? Compare only a common reporting date;
-- do not take each country's maximum across different dates.
-- Null/invalid values receive no rank; ties share the same rank.
-- BEGIN COUNTRY LOGIC
SELECT continent, location, report_date, population, total_cases, total_deaths,
       reported_cases_per_100, reported_deaths_per_100_cases, reported_deaths_per_100k,
       CASE WHEN reported_cases_per_100 IS NOT NULL THEN
            DENSE_RANK() OVER (ORDER BY reported_cases_per_100 DESC) END AS cases_per_100_rank,
       CASE WHEN total_deaths >= 0 THEN
            DENSE_RANK() OVER (ORDER BY CASE WHEN total_deaths >= 0 THEN total_deaths END DESC) END AS cumulative_deaths_rank,
       CASE WHEN reported_deaths_per_100k IS NOT NULL THEN
            DENSE_RANK() OVER (ORDER BY reported_deaths_per_100k DESC) END AS deaths_per_100k_rank
FROM #CountryMetrics
WHERE report_date = @as_of
ORDER BY CASE WHEN reported_cases_per_100 IS NULL THEN 1 ELSE 0 END,
         reported_cases_per_100 DESC, location;
-- END COUNTRY LOGIC

-- 3. How do reported cumulative deaths compare across continents at a
-- common cutoff? Include only positive-population/data-available locations
-- in the rate denominator. Do not take MAX of one country's death count.
-- Existing-location count gives reporting coverage, not population coverage.
-- BEGIN CONTINENT LOGIC
;WITH known_locations AS (
    SELECT continent, COUNT(DISTINCT location) AS locations_known
    FROM #CountryDay
    WHERE report_date <= @as_of
    GROUP BY continent
),
snapshot AS (
    SELECT continent, COUNT(*) AS locations_reporting,
           SUM(CASE WHEN total_deaths >= 0 THEN total_deaths END) AS cumulative_reported_deaths,
           SUM(CASE WHEN total_deaths >= 0 AND population > 0 THEN total_deaths END) AS rate_deaths,
           SUM(CASE WHEN total_deaths >= 0 AND population > 0 THEN population END) AS rate_population,
           SUM(CASE WHEN total_deaths >= 0 AND population > 0 THEN 1 ELSE 0 END) AS locations_with_rate_data
    FROM #CountryDay
    WHERE report_date = @as_of
    GROUP BY continent
)
SELECT @as_of AS report_date, k.continent, k.locations_known,
       COALESCE(s.locations_reporting,0) AS locations_reporting,
       COALESCE(s.locations_with_rate_data,0) AS locations_with_rate_data,
       s.cumulative_reported_deaths, s.rate_population,
       100000.0 * s.rate_deaths / NULLIF(s.rate_population,0) AS reported_deaths_per_100k
FROM known_locations k LEFT JOIN snapshot s ON s.continent = k.continent
ORDER BY k.continent;
-- END CONTINENT LOGIC

-- 4. How do reported global cumulative cases and deaths compare?
-- "Global" here means aggregate of disjoint source country/territory rows,
-- not the source's separate World aggregate. No regional double counting.
-- The ratio uses observations with BOTH valid cumulative case/death counts.
-- Report those matched totals and coverage separately from all available totals.
-- Deaths exceeding reported cases are flagged as a reporting inconsistency,
-- not silently corrected; interpret the aggregate ratio with this exception.
-- BEGIN GLOBAL LOGIC
;WITH known AS (
    SELECT COUNT(DISTINCT location) AS locations_known
    FROM #CountryDay WHERE report_date <= @as_of
), snapshot AS (
    SELECT COUNT(*) AS locations_reporting,
           COUNT(CASE WHEN total_cases >= 0 THEN 1 END) AS locations_with_cases,
           COUNT(CASE WHEN total_deaths >= 0 THEN 1 END) AS locations_with_deaths,
           SUM(CASE WHEN total_cases >= 0 THEN total_cases END) AS cumulative_reported_cases,
           SUM(CASE WHEN total_deaths >= 0 THEN total_deaths END) AS cumulative_reported_deaths,
           SUM(CASE WHEN total_cases >= 0 AND total_deaths >= 0 THEN total_cases END) AS matched_cases,
           SUM(CASE WHEN total_cases >= 0 AND total_deaths >= 0 THEN total_deaths END) AS matched_deaths,
           COUNT(CASE WHEN total_cases >= 0 AND total_deaths >= 0 THEN 1 END) AS matched_locations,
           COUNT(CASE WHEN total_cases >= 0 AND total_deaths > total_cases THEN 1 END) AS deaths_exceed_cases_locations
    FROM #CountryDay WHERE report_date = @as_of
)
SELECT @as_of AS report_date, k.locations_known, s.locations_reporting,
       s.locations_with_cases, s.locations_with_deaths, s.matched_locations,
       s.deaths_exceed_cases_locations,
       s.cumulative_reported_cases, s.cumulative_reported_deaths,
       s.matched_cases, s.matched_deaths,
       100.0 * s.matched_deaths / NULLIF(s.matched_cases,0) AS reported_deaths_per_100_matched_cases
FROM known k CROSS JOIN snapshot s;
-- END GLOBAL LOGIC

-- 5. Daily reported totals and reporting-window totals.
-- Compare dates alongside coverage. Preserve negative corrections and keep
-- missing reports unknown; deaths and new cases on the same day are not the
-- same cohort, so their daily ratio is not a fatality estimate.
-- BEGIN DAILY LOGIC
SELECT report_date, COUNT(*) AS locations_in_source,
       COUNT(new_cases) AS locations_reporting_cases,
       COUNT(new_deaths) AS locations_reporting_deaths,
       SUM(new_cases) AS reported_new_cases,
       SUM(new_deaths) AS reported_new_deaths
FROM #CountryDay
WHERE report_date >= @period_start AND report_date <= @as_of
GROUP BY report_date
ORDER BY report_date;
-- END DAILY LOGIC

-- BEGIN PERIOD LOGIC
SELECT @period_start AS period_start, @as_of AS period_end,
       COUNT(*) AS country_day_rows,
       COUNT(new_cases) AS country_days_reporting_cases,
       COUNT(new_deaths) AS country_days_reporting_deaths,
       SUM(new_cases) AS reported_new_cases,
       SUM(new_deaths) AS reported_new_deaths
FROM #CountryDay
WHERE report_date >= @period_start AND report_date <= @as_of;
-- END PERIOD LOGIC

-- 6. What does accumulated reported vaccine administration look like?
-- A dose is not a person. Missing dates and reporting gaps mean this is a
-- partial running sum, NOT the number/percentage of vaccinated people.
-- BEGIN DOSE LOGIC
;WITH dose_history AS (
    SELECT location, report_date, new_doses, reported_total_doses,
           SUM(new_doses) OVER (
               PARTITION BY location ORDER BY report_date
               ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
           ) AS cumulative_reported_doses,
           COUNT(new_doses) OVER (
               PARTITION BY location ORDER BY report_date
               ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
           ) AS observed_reporting_days
    FROM #VaccinationDay
    WHERE report_date <= @as_of
)
SELECT v.location, v.report_date, d.population, v.new_doses,
       v.cumulative_reported_doses, v.observed_reporting_days,
       v.reported_total_doses,
       CASE WHEN d.population > 0 AND v.reported_total_doses >= 0
            THEN 100.0 * v.reported_total_doses / NULLIF(d.population,0) END
           AS source_reported_doses_per_100,
       CASE WHEN d.population > 0
            THEN 100.0 * v.cumulative_reported_doses / NULLIF(d.population,0) END
           AS cumulative_reported_doses_per_100
-- Both dose measures are output on their observed dates, not historical
-- MAX(): revisions may reduce the published source total. The source total
-- may include administrations not present in this extract's daily rows.
FROM dose_history v
LEFT JOIN #CountryDay d ON d.location = v.location AND d.report_date = v.report_date
WHERE v.report_date >= @period_start
ORDER BY v.location, v.report_date;
-- END DOSE LOGIC
