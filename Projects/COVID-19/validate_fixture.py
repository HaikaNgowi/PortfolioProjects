"""Run the three analytical SELECT sections against fictional SQLite staging data.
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
CREATE TABLE VaccinationDay (location TEXT, report_date TEXT, new_doses REAL);
INSERT INTO CountryDay VALUES
('North','Example A','2025-01-01',1000,90,3,10,1),
('North','Example A','2025-01-03',1000,120,5,30,2),
('North','Example B','2025-01-03',2000,0,7,0,2),
('North','Example C','2025-01-01',3000,100,10,5,1),
('South','Example D','2025-01-03',0,15,2,2,1),
('South','Example E','2025-01-03',1000,NULL,NULL,NULL,NULL),
('West','Example F','2025-01-01',500,10,1,1,0);
INSERT INTO VaccinationDay VALUES
('Example A','2025-01-01',1000),
('Example A','2025-01-02',200),
('Example A','2025-01-03',NULL),
('Example B','2025-01-03',0),
('Example E','2025-01-03',NULL);
""")

def result(name):
    query=sql.split(f"-- BEGIN {name} LOGIC")[1].split(f"-- END {name} LOGIC")[0]
    query=query.strip().lstrip(";").replace("#CountryDay","CountryDay").replace("#VaccinationDay","VaccinationDay").replace("@as_of","'2025-01-03'")
    return list(db.execute(query))

country={r["location"]:r for r in result("COUNTRY")}
assert len(country)==4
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
