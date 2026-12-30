/*
COVID-19 | reported burden and vaccination reporting
SQL Server 2017+; run in an isolated database with dbo.CovidDeath
and dbo.CovidVaccinations. Read-only source tables, session-local staging.
*/
SET NOCOUNT ON;
DROP TABLE IF EXISTS #CountryDay;
DROP TABLE IF EXISTS #VaccinationDay;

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

-- Vaccination reporting series is staged independently so missing death rows
-- cannot remove valid vaccination observations before the rolling calculation.
SELECT NULLIF(TRIM(location),'') AS location,
       TRY_CONVERT(date, NULLIF(TRIM(CONVERT(nvarchar(100), [date], 23)),''), 23) AS report_date,
       TRY_CONVERT(decimal(28,4), NULLIF(TRIM(CONVERT(nvarchar(100), new_vaccinations)),'')) AS new_doses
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

-- 1. What does the common reporting date show for each location?
-- These are reported cases/deaths, not true infections or individual risk.
-- Repeated infections may make cumulative cases per 100 greater than 100.
-- BEGIN COUNTRY LOGIC
SELECT continent, location, report_date, population, total_cases, total_deaths,
       CASE WHEN population > 0 AND total_cases >= 0
            THEN 100.0 * total_cases / NULLIF(population,0) END AS reported_cases_per_100,
       CASE WHEN total_cases > 0 AND total_deaths >= 0
            THEN 100.0 * total_deaths / NULLIF(total_cases,0) END AS reported_deaths_per_100_cases,
       CASE WHEN population > 0 AND total_deaths >= 0
            THEN 100000.0 * total_deaths / NULLIF(population,0) END AS reported_deaths_per_100k
FROM #CountryDay
WHERE report_date = @as_of
ORDER BY continent, location;
-- END COUNTRY LOGIC

-- 2. How do reported cumulative deaths compare across continents at a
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

-- 3. How do daily reported totals move together? Show reporting counts
-- separately for both totals; preserve negative source corrections. No daily fatality
-- rate: deaths and newly reported cases on a day are not the same cohort.
SELECT report_date, COUNT(*) AS locations_in_source,
       COUNT(new_cases) AS locations_reporting_cases,
       COUNT(new_deaths) AS locations_reporting_deaths,
       SUM(new_cases) AS reported_new_cases,
       SUM(new_deaths) AS reported_new_deaths
FROM #CountryDay
WHERE report_date <= @as_of
GROUP BY report_date
ORDER BY report_date;

-- 4. What does accumulated reported vaccine administration look like?
-- A dose is not a person. Missing dates and reporting gaps mean this is a
-- partial running sum, NOT the number/percentage of vaccinated people.
-- BEGIN DOSE LOGIC
;WITH dose_history AS (
    SELECT location, report_date, new_doses,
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
       CASE WHEN d.population > 0
            THEN 100.0 * v.cumulative_reported_doses / NULLIF(d.population,0) END
           AS cumulative_reported_doses_per_100
FROM dose_history v
LEFT JOIN #CountryDay d ON d.location = v.location AND d.report_date = v.report_date
ORDER BY v.location, v.report_date;
-- END DOSE LOGIC
