"""Run the analytical SELECT sections against fictional SQLite staging data.
This checks core aggregation and window logic; SQL Server ingestion/guards are not executed.
"""
from pathlib import Path
import sqlite3

sql = Path(__file__).with_name("Coronavirus_Pandemic_Analysis.sql").read_text()
db = sqlite3.connect(":memory:")
db.row_factory=sqlite3.Row
db.executescript("""
CREATE TABLE CountryDay (
    continent TEXT, location TEXT, report_date TEXT, population REAL,
    total_cases REAL, total_deaths REAL, new_cases REAL, new_deaths REAL);
CREATE TABLE VaccinationDay (location TEXT, report_date TEXT, new_doses REAL, reported_total_doses REAL);
INSERT INTO CountryDay VALUES
('North','Example A','2025-01-01',1000,90,3,10,1),
('North','Example A','2025-01-03',1000,120,5,30,2),
('North','Example B','2025-01-03',2000,0,7,0,2),
('North','Example C','2025-01-01',3000,100,10,5,1),
('South','Example D','2025-01-03',0,15,2,2,1),
('South','Example E','2025-01-03',1000,NULL,NULL,NULL,NULL),
('West','Example F','2025-01-01',500,10,1,1,0),
('East','Example G','2025-01-03',800,50,NULL,5,NULL),
('East','Example H','2025-01-03',700,NULL,4,NULL,-1);
INSERT INTO VaccinationDay VALUES
('Example A','2025-01-01',1000,1000),
('Example A','2025-01-02',200,1250),
('Example A','2025-01-03',NULL,1190),
('Example B','2025-01-03',0,0),
('Example E','2025-01-03',NULL,NULL);
""")

def section(name):
    query=sql.split(f"-- BEGIN {name} LOGIC")[1].split(f"-- END {name} LOGIC")[0]
    query=query.strip().lstrip(";").replace("#CountryDay","CountryDay").replace("#VaccinationDay","VaccinationDay").replace("@as_of","'2025-01-03'")
    return query.replace("#CountryMetrics","CountryMetrics").replace("@period_start","'2025-01-01'").replace("@focus_location","'Example A'").replace("INTO CountryMetrics","")

db.execute("CREATE TABLE CountryMetrics AS " + section("METRIC"))

def result(name):
    return list(db.execute(section(name)))

country={r["location"]:r for r in result("COUNTRY")}
assert len(country)==6
assert country["Example A"]["reported_cases_per_100"]==12
assert country["Example B"]["reported_deaths_per_100_cases"] is None
assert country["Example D"]["reported_deaths_per_100k"] is None
assert country["Example E"]["reported_cases_per_100"] is None
continent={r["continent"]:r for r in result("CONTINENT")}
assert continent["North"]["cumulative_reported_deaths"]==12
assert continent["North"]["locations_known"]==3 and continent["North"]["locations_reporting"]==2
assert continent["North"]["rate_population"]==3000
assert continent["North"]["reported_deaths_per_100k"]==400
assert continent["South"]["reported_deaths_per_100k"] is None
assert continent["West"]["locations_reporting"]==0 and continent["West"]["cumulative_reported_deaths"] is None
doses={(r["location"],r["report_date"]):r for r in result("DOSE")}
assert doses[("Example A","2025-01-03")]["cumulative_reported_doses"]==1200
assert doses[("Example A","2025-01-03")]["cumulative_reported_doses_per_100"]==120
assert doses[("Example A","2025-01-03")]["observed_reporting_days"]==2
assert doses[("Example A","2025-01-02")]["population"] is None
assert doses[("Example B","2025-01-03")]["cumulative_reported_doses"]==0
assert doses[("Example E","2025-01-03")]["cumulative_reported_doses"] is None
print("PASS: 17 fixture assertions; SQL Server execution not tested.")

assert country["Example A"]["cases_per_100_rank"]==1
assert country["Example G"]["cases_per_100_rank"]==2
assert country["Example D"]["cases_per_100_rank"] is None
assert country["Example B"]["cumulative_deaths_rank"]==1
assert country["Example B"]["deaths_per_100k_rank"]==3  # 350 per 100k; H and A are higher
trend=result("TREND")
assert [r["report_date"] for r in trend]==["2025-01-01","2025-01-03"]
assert [r["reported_cases_per_100"] for r in trend]==[9,12]
global_row=result("GLOBAL")[0]
assert global_row["locations_known"]==8 and global_row["locations_reporting"]==6
assert global_row["locations_with_cases"]==4 and global_row["locations_with_deaths"]==4
assert global_row["matched_locations"]==3 and global_row["deaths_exceed_cases_locations"]==1
assert global_row["cumulative_reported_cases"]==185 and global_row["cumulative_reported_deaths"]==18
assert global_row["matched_cases"]==135 and global_row["matched_deaths"]==14
assert abs(global_row["reported_deaths_per_100_matched_cases"]-100*14/135)<1e-8
daily={r["report_date"]:r for r in result("DAILY")}
assert daily["2025-01-03"]["reported_new_cases"]==37
assert daily["2025-01-03"]["reported_new_deaths"]==4
assert daily["2025-01-03"]["locations_reporting_cases"]==4
period=result("PERIOD")[0]
assert period["reported_new_cases"]==53 and period["reported_new_deaths"]==6
assert period["country_day_rows"]==9
assert doses[("Example A","2025-01-03")]["reported_total_doses"]==1190
assert doses[("Example A","2025-01-03")]["source_reported_doses_per_100"]==119
assert doses[("Example A","2025-01-03")]["reported_total_doses"]<doses[("Example A","2025-01-02")]["reported_total_doses"]
print("PASS: 21 additional detail assertions (38 total).")
