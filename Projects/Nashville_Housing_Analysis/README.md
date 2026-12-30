# Nashville Housing | Transaction Data Quality

**SQL Server · Data preparation · Quality controls**

The aim is to prepare transaction records for downstream sales analysis without changing the original source. The audit establishes how many records are usable, where address recovery is reliable, and which records need review before exclusion.

### Workflow
- Normalize dates, vacancy status, text and prices. Blank/invalid values remain missing; unrecognized vacancy codes become Unknown.
- Recover a missing property address only when the parcel has one distinct observed address. Conflicting parcel addresses are not guessed.
- Split property and owner address components only when the expected delimiter structure is present. Malformed addresses are reviewable rather than fatal.
- Rank plausible duplicate transactions by the complete parcel/address/price/date/legal-reference key using `ROW_NUMBER()`. Prefer the observed-address record and use unique transaction ID as the deterministic tie-breaker. Incomplete keys are held for review, not silently deduplicated.
- Reconcile candidate, duplicate and incomplete-key counts against the original row count. Review duplicate candidates before excluding them from analytical outputs.

### Reproduce
Import the original Nashville housing extract that accompanies the legacy project into an isolated SQL Server 2017+ database as `dbo.NashvilleHousing`. The script expects `UniqueID ` (trailing space in the legacy header), `ParcelID`, `PropertyAddress`, `OwnerAddress`, `SaleDate`, `SalePrice`, `LegalReference` and `SoldAsVacant`. If the import renamed the ID header, adapt the two references accordingly. Import dates as ISO YYYY-MM-DD, US MM/DD/YYYY, or native date values; use a numeric or blank price field. Run [Housing_Data_Cleaning.sql](Housing_Data_Cleaning.sql) in that database. Results are session-local; there are no permanent schema changes or source-table updates.

The source extract was not included in this repository and its exact edition and redistribution rights are not verified. No transaction-level data, owner names, or production counts are published here. The duplicate key is a review heuristic, not a guarantee two legal transactions are identical. Validate candidate exclusions and any ambiguous sale dates against the source before using the cleaned results.

### Validation
Run `python validate_fixture.py` (standard library only). It checks the audit CTE through a SQLite compatibility adapter using seven fictional transactions, including unique/conflicting parcel addresses, malformed address fields, missing prices, invalid dates and deterministic duplicate selection. This is a logic check, not SQL Server execution or verification against the historical extract.

### Detailed result sets

The script preserves the substantive original cleaning steps as explicit, reviewable outputs:

| Step | Result | What to inspect |
|---|---|---|
| 1 | Reconciliation | Source vs candidate, duplicate, incomplete-key counts and quality exceptions |
| 2 | Date and price conversion | Missing vs invalid vs parsed fields; original text alongside converted values for exceptions |
| 3 | Parcel address recovery and splitting | Missing-before vs missing-after counts per resolution status; both property street/city and owner street/city/state; malformed or unresolved addresses |
| 4 | Vacancy standardization | Source code to canonical status frequency table, including unknowns |
| 5 | Duplicate groups | Every member of a suspected group, the deterministic rank and group size; separate incomplete-key review |
| 6 | Analytical projection | Explicit cleaned fields in place of dropping source columns |

The detailed result sets are session-local diagnostic outputs. They are not portfolio datasets. Avoid publishing address-level exception rows or source identifiers.

For a fresh SQL Server import, use the SQL Server Management Studio flat-file import wizard or another approved import method in an isolated database. Confirm the column headers, data types and row count before running the script. There is no need to enable distributed queries or change server-wide security settings.

The restored detail checks add 11 assertions to the initial 13, covering actual conversion, parcel-address, vacancy and duplicate-group result sets.
