/*
Nashville housing | transaction quality audit
SQL Server 2017+; run in an isolated database containing dbo.NashvilleHousing.
No source updates, permanent DDL, or deletions. Review duplicates before export.
*/
SET NOCOUNT ON;
DROP TABLE IF EXISTS #HousingAudit;

-- The import header in the original extract contains a trailing space.
-- The ID must uniquely identify each source row.
IF EXISTS (
    SELECT [UniqueID ] FROM dbo.NashvilleHousing
    GROUP BY [UniqueID ] HAVING [UniqueID ] IS NULL OR COUNT(*) > 1
)
    THROW 50001, 'UniqueID must be populated and unique before cleaning.', 1;

-- Build a row-level audit once; each subsequent result uses the same rules.
-- The raw-value columns and resolution status are for local QA, not publication.
-- BEGIN AUDIT LOGIC
;WITH normalized AS (
    SELECT [UniqueID ] AS transaction_id,
           NULLIF(TRIM(ParcelID), '') AS parcel_id,
           NULLIF(TRIM(PropertyAddress), '') AS property_address_raw,
           NULLIF(TRIM(OwnerAddress), '') AS owner_address_raw,
           NULLIF(TRIM(CONVERT(nvarchar(100), SalePrice)), '') AS sale_price_raw,
           NULLIF(TRIM(CONVERT(nvarchar(100), SaleDate, 23)), '') AS sale_date_raw,
           TRY_CONVERT(decimal(19,2), NULLIF(TRIM(CONVERT(nvarchar(100), SalePrice)), '')) AS sale_price,
           COALESCE(TRY_CONVERT(date, NULLIF(TRIM(CONVERT(nvarchar(100), SaleDate, 23)), ''), 23),
                    TRY_CONVERT(date, NULLIF(TRIM(CONVERT(nvarchar(100), SaleDate, 23)), ''), 101)) AS sale_date,
           NULLIF(TRIM(LegalReference), '') AS legal_reference,
           UPPER(NULLIF(TRIM(SoldAsVacant), '')) AS vacant_raw
    FROM dbo.NashvilleHousing
),
parcel_address AS (
    SELECT parcel_id,
           MIN(property_address_raw) AS single_address,
           COUNT(DISTINCT UPPER(property_address_raw)) AS address_variants
    FROM normalized
    WHERE parcel_id IS NOT NULL AND property_address_raw IS NOT NULL
    GROUP BY parcel_id
),
resolved AS (
    SELECT n.*,
           p.address_variants AS parcel_address_variants,
           COALESCE(n.property_address_raw,
                    CASE WHEN p.address_variants = 1 THEN p.single_address END) AS property_address,
           CASE WHEN n.property_address_raw IS NOT NULL THEN 'Observed'
                WHEN p.address_variants = 1 THEN 'Filled from parcel'
                WHEN p.address_variants > 1 THEN 'Conflicting parcel addresses'
                ELSE 'Missing' END AS address_status,
           CASE WHEN vacant_raw IN ('Y','YES') THEN 'Yes'
                WHEN vacant_raw IN ('N','NO') THEN 'No'
                ELSE 'Unknown' END AS sold_as_vacant
    FROM normalized n
    LEFT JOIN parcel_address p ON p.parcel_id = n.parcel_id
),
positions AS (
    SELECT r.*,
           CHARINDEX(',', property_address) AS property_comma,
           CHARINDEX(',', owner_address_raw) AS owner_first_comma,
           CHARINDEX(',', owner_address_raw,
                     CHARINDEX(',', owner_address_raw) + 1) AS owner_second_comma,
           LEN(property_address) - LEN(REPLACE(property_address, ',', '')) AS property_commas,
           LEN(owner_address_raw) - LEN(REPLACE(owner_address_raw, ',', '')) AS owner_commas
    FROM resolved r
),
ranked AS (
    SELECT *,
           CASE WHEN parcel_id IS NOT NULL AND property_address IS NOT NULL
                     AND sale_price IS NOT NULL AND sale_date IS NOT NULL
                     AND legal_reference IS NOT NULL AND address_status <> 'Conflicting parcel addresses'
                THEN ROW_NUMBER() OVER (
                    PARTITION BY parcel_id, UPPER(property_address), sale_price,
                                 sale_date, UPPER(legal_reference)
                    ORDER BY CASE WHEN address_status = 'Observed' THEN 0 ELSE 1 END,
                             transaction_id)
                END AS duplicate_rank,
           CASE WHEN parcel_id IS NOT NULL AND property_address IS NOT NULL
                     AND sale_price IS NOT NULL AND sale_date IS NOT NULL
                     AND legal_reference IS NOT NULL AND address_status <> 'Conflicting parcel addresses'
                THEN COUNT(*) OVER (
                    PARTITION BY parcel_id, UPPER(property_address), sale_price,
                                 sale_date, UPPER(legal_reference))
                END AS duplicate_group_size
    FROM positions
)
SELECT transaction_id, parcel_id, sale_date_raw, sale_date, sale_price_raw, sale_price, legal_reference,
       CASE WHEN sale_date_raw IS NULL THEN 'Missing'
            WHEN sale_date IS NULL THEN 'Invalid'
            ELSE 'Parsed' END AS date_status,
       CASE WHEN sale_price_raw IS NULL THEN 'Missing'
            WHEN sale_price IS NULL THEN 'Invalid'
            ELSE 'Parsed' END AS price_status,
       property_address_raw, property_address, address_status, parcel_address_variants,
       CASE WHEN property_commas = 1 AND property_comma > 1
            THEN NULLIF(TRIM(LEFT(property_address, property_comma - 1)), '') END AS property_street,
       CASE WHEN property_commas = 1 AND property_comma > 1
            THEN NULLIF(TRIM(SUBSTRING(property_address, property_comma + 1, LEN(property_address))), '') END AS property_city,
       owner_address_raw,
       CASE WHEN owner_commas = 2 AND owner_first_comma > 1
            THEN NULLIF(TRIM(LEFT(owner_address_raw, owner_first_comma - 1)), '') END AS owner_street,
       CASE WHEN owner_commas = 2 AND owner_second_comma > owner_first_comma + 1
            THEN NULLIF(TRIM(SUBSTRING(owner_address_raw, owner_first_comma + 1,
                                    owner_second_comma - owner_first_comma - 1)), '') END AS owner_city,
       CASE WHEN owner_commas = 2 AND owner_second_comma > owner_first_comma + 1
            THEN NULLIF(TRIM(SUBSTRING(owner_address_raw, owner_second_comma + 1,
                                    LEN(owner_address_raw))), '') END AS owner_state,
       vacant_raw, sold_as_vacant,
       duplicate_rank, duplicate_group_size,
       CASE WHEN duplicate_rank > 1 THEN 'Review duplicate'
            WHEN duplicate_rank IS NULL THEN 'Review incomplete key'
            ELSE 'Keep candidate' END AS transaction_status
INTO #HousingAudit
FROM ranked;
-- END AUDIT LOGIC

-- 1. Reconcile the source and candidate record population before any export.
-- Compare this with the original row count; candidate + duplicate + incomplete
-- must equal source rows. A malformed address is not automatically a duplicate.
SELECT COUNT(*) AS source_rows,
       SUM(CASE WHEN transaction_status = 'Keep candidate' THEN 1 ELSE 0 END) AS keep_candidates,
       SUM(CASE WHEN transaction_status = 'Review duplicate' THEN 1 ELSE 0 END) AS duplicate_candidates,
       SUM(CASE WHEN transaction_status = 'Review incomplete key' THEN 1 ELSE 0 END) AS incomplete_key_rows,
       SUM(CASE WHEN address_status = 'Filled from parcel' THEN 1 ELSE 0 END) AS filled_addresses,
       SUM(CASE WHEN address_status = 'Conflicting parcel addresses' THEN 1 ELSE 0 END) AS conflicting_addresses,
       SUM(CASE WHEN property_city IS NULL THEN 1 ELSE 0 END) AS missing_or_unparsed_city,
       SUM(CASE WHEN date_status = 'Invalid' THEN 1 ELSE 0 END) AS invalid_sale_dates,
       SUM(CASE WHEN price_status = 'Invalid' THEN 1 ELSE 0 END) AS invalid_sale_prices,
       SUM(CASE WHEN sold_as_vacant = 'Unknown' THEN 1 ELSE 0 END) AS unknown_vacancy
FROM #HousingAudit;

-- 2. Date and price normalization. Separate missing from invalid values,
-- and retain the input text next to the converted output for targeted review.
-- BEGIN CONVERSION LOGIC
SELECT date_status, price_status, COUNT(*) AS records
FROM #HousingAudit
GROUP BY date_status, price_status
ORDER BY date_status, price_status;
-- END CONVERSION LOGIC

SELECT transaction_id, sale_date_raw, sale_date, date_status,
       sale_price_raw, sale_price, price_status
FROM #HousingAudit
WHERE date_status <> 'Parsed' OR price_status <> 'Parsed'
ORDER BY transaction_id;

-- 3. Address recovery before/after. The original self-join could return
-- several candidates per missing row. Here the parcel lookup is one row per parcel.
-- BEGIN ADDRESS LOGIC
SELECT address_status, COUNT(*) AS records,
       SUM(CASE WHEN property_address_raw IS NULL THEN 1 ELSE 0 END) AS missing_before,
       SUM(CASE WHEN property_address IS NULL THEN 1 ELSE 0 END) AS missing_after,
       SUM(CASE WHEN property_street IS NULL OR property_city IS NULL THEN 1 ELSE 0 END) AS property_parse_exceptions,
       SUM(CASE WHEN owner_address_raw IS NOT NULL AND
                     (owner_street IS NULL OR owner_city IS NULL OR owner_state IS NULL)
                THEN 1 ELSE 0 END) AS owner_parse_exceptions
FROM #HousingAudit
GROUP BY address_status
ORDER BY address_status;
-- END ADDRESS LOGIC

-- Review unresolved addresses and delimiter errors locally; raw street
-- addresses are not intended for the public portfolio.
SELECT transaction_id, parcel_id, property_address_raw, property_address,
       property_street, property_city, owner_address_raw, owner_street,
       owner_city, owner_state, address_status, parcel_address_variants
FROM #HousingAudit
WHERE parcel_address_variants > 1 OR property_street IS NULL OR property_city IS NULL
   OR (owner_address_raw IS NOT NULL AND
       (owner_street IS NULL OR owner_city IS NULL OR owner_state IS NULL))
ORDER BY parcel_id, transaction_id;

-- 4. Verify normalization of Y/N/Yes/No and inspect other observed values.
-- BEGIN VACANCY LOGIC
SELECT vacant_raw, sold_as_vacant, COUNT(*) AS records
FROM #HousingAudit
GROUP BY vacant_raw, sold_as_vacant
ORDER BY sold_as_vacant, vacant_raw;
-- END VACANCY LOGIC

-- 5. Inspect every member of each suspected duplicate group, including
-- the retained candidate. Incomplete keys remain separate review records.
-- BEGIN DUPLICATE LOGIC
SELECT transaction_id, parcel_id, property_address, sale_date, sale_price,
       legal_reference, address_status, duplicate_group_size, duplicate_rank,
       transaction_status
FROM #HousingAudit
WHERE duplicate_group_size > 1
ORDER BY parcel_id, UPPER(property_address), sale_price, sale_date,
         UPPER(legal_reference), duplicate_rank;
-- END DUPLICATE LOGIC

SELECT transaction_id, parcel_id, sale_date, sale_price, address_status,
       duplicate_rank, transaction_status
FROM #HousingAudit
WHERE transaction_status = 'Review incomplete key'
ORDER BY transaction_id;

-- 6. Candidate output with explicit analytical columns, not SELECT *.
-- This replaces the original destructive column drops. The source remains
-- intact for reconciliation and historical audit. Street/owner identifiers
-- are excluded from this analytical projection; local audits above retain
-- the address components if needed for QA.
SELECT transaction_id, parcel_id, sale_date, sale_price, property_city,
       owner_city, owner_state, sold_as_vacant
FROM #HousingAudit
WHERE transaction_status = 'Keep candidate'
ORDER BY transaction_id;
