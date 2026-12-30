"""Fixture-only checks; SQLite compatibility adapter for audit CTE, not SQL Server validation."""
from datetime import datetime
from pathlib import Path
import re
import sqlite3

sql = Path(__file__).with_name("Housing_Data_Cleaning.sql").read_text()
query = sql.split("-- BEGIN AUDIT LOGIC")[1].split("-- END AUDIT LOGIC")[0].strip().lstrip(";")
query = query.replace("dbo.NashvilleHousing", "NashvilleHousing")
query = query.replace("INTO #HousingAudit", "")
query = query.replace("CONVERT(nvarchar(100), SalePrice)", "CAST(SalePrice AS TEXT)")
query = query.replace("CONVERT(nvarchar(100), SaleDate, 23)", "CAST(SaleDate AS TEXT)")
query = query.replace("TRY_CONVERT(decimal(19,2),", "try_decimal(")
query = query.replace("TRY_CONVERT(date,", "try_date(")
query = re.sub(r"\bLEFT\(", "left_text(", query)
query = re.sub(r"\bLEN\(", "length(", query)

def charindex(needle, haystack, start=1):
    if haystack is None or needle is None or start is None:
        return None
    return haystack.find(needle, start-1) + 1

def try_date(value, style):
    try:
        return datetime.strptime(value, "%Y-%m-%d" if style == 23 else "%m/%d/%Y").date().isoformat()
    except (TypeError, ValueError):
        return None

def try_decimal(value):
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return None

db = sqlite3.connect(":memory:")
db.row_factory = sqlite3.Row
db.create_function("charindex", -1, charindex)
db.create_function("try_date", 2, try_date)
db.create_function("try_decimal", 1, try_decimal)
db.create_function("left_text", 2, lambda s,n: s[:n] if s is not None and n is not None else None)
db.execute("""CREATE TABLE NashvilleHousing (
    [UniqueID ] INTEGER, ParcelID TEXT, PropertyAddress TEXT, OwnerAddress TEXT,
    SaleDate TEXT, SalePrice TEXT, LegalReference TEXT, SoldAsVacant TEXT)""")
# Fictional addresses and transactions only.
db.executemany("INSERT INTO NashvilleHousing VALUES (?,?,?,?,?,?,?,?)", [
    (1,"P1",None,"Test Road, Demo City, TN","2025-01-01","100","R1","y"),
    (2,"P1","1 Example Rd, Demo City","Test Road, Demo City, TN","01/01/2025","100","R1","Yes"),
    (3,"P2","2 Example Rd, Demo City",None,"2025-01-01","100","R2","N"),
    (4,"P2","3 Example Rd, Demo City",None,"2025-02-01","101","R3","n"),
    (5,"P2",None,None,"2025-03-01","105","R4","maybe"),
    (6,"P3","Malformed address","Too,many,comma,parts","bad date","100","R5",""),
    (7,"P4","4 Example Rd, Demo City",None,"2025-05-01","","R6","N"),
])
rows = {r["transaction_id"]:r for r in db.execute(query)}
assert len(rows)==7
assert rows[1]["address_status"]=="Filled from parcel"
assert rows[1]["transaction_status"]=="Review duplicate"
assert rows[2]["transaction_status"]=="Keep candidate"
assert rows[2]["property_city"]=="Demo City"
assert rows[2]["owner_state"]=="TN"
assert rows[5]["address_status"]=="Conflicting parcel addresses"
assert rows[5]["property_address"] is None and rows[5]["parcel_address_variants"]==2 and rows[3]["parcel_address_variants"]==2
assert rows[5]["sold_as_vacant"]=="Unknown"
assert rows[6]["property_city"] is None and rows[6]["owner_state"] is None
assert rows[6]["duplicate_rank"] is None
assert rows[7]["sale_price"] is None and rows[7]["duplicate_rank"] is None
assert sum(r["transaction_status"]=="Keep candidate" for r in rows.values())==3
print("PASS: 13 fixture assertions; SQL Server execution not tested.")

# Check the restored QA result sets against the audit rows, not hand-built results.
db.execute("CREATE TABLE HousingAudit AS " + query)
def result(name):
    sql_section=sql.split(f"-- BEGIN {name} LOGIC")[1].split(f"-- END {name} LOGIC")[0]
    return list(db.execute(sql_section.replace("#HousingAudit","HousingAudit")))

assert rows[2]["owner_street"]=="Test Road"
assert rows[2]["sale_date_raw"]=="01/01/2025" and rows[2]["sale_date"]=="2025-01-01"
assert rows[6]["date_status"]=="Invalid"
assert rows[7]["price_status"]=="Missing"
assert rows[1]["duplicate_group_size"]==rows[2]["duplicate_group_size"]==2

conversion={(r["date_status"],r["price_status"]):r["records"] for r in result("CONVERSION")}
assert conversion=={("Parsed","Parsed"):5,("Invalid","Parsed"):1,("Parsed","Missing"):1}
address={r["address_status"]:r for r in result("ADDRESS")}
assert address["Filled from parcel"]["missing_before"]==1 and address["Filled from parcel"]["missing_after"]==0
assert address["Conflicting parcel addresses"]["missing_before"]==1 and address["Conflicting parcel addresses"]["missing_after"]==1
assert address["Observed"]["owner_parse_exceptions"]==1
vacancy={(r["vacant_raw"],r["sold_as_vacant"]):r["records"] for r in result("VACANCY")}
assert vacancy[("Y","Yes")]==vacancy[("YES","Yes")]==1 and vacancy[("N","No")]==3
duplicates=result("DUPLICATE")
assert [(r["transaction_id"],r["duplicate_rank"]) for r in duplicates]==[(2,1),(1,2)]
print("PASS: 11 additional detail assertions (24 total).")
