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

-- BEGIN AUDIT LOGIC
;WITH normalized AS (
    SELECT [UniqueID ] AS transaction_id,
           NULLIF(TRIM(ParcelID), '') AS parcel_id,
           NULLIF(TRIM(PropertyAddress), '') AS property_address_raw,
           NULLIF(TRIM(OwnerAddress), '') AS owner_address_raw,
           TRY_CONVERT(decimal(19,2), NULLIF(TRIM(CONVERT(nvarchar(100), SalePrice)), '')) AS sale_price,
           COALESCE(TRY_CONVERT(date, NULLIF(TRIM(CONVERT(nvarchar(100), SaleDate, 23)), ''), 23),
                    TRY_CONVERT(date, NULLIF(TRIM(CONVERT(nvarchar(100), SaleDate, 23)), ''), 101)) AS sale_date,
           NULLIF(TRIM(LegalReference), '') AS legal_reference,
           UPPER(NULLIF(TRIM(SoldAsVacant), '')) AS vacant_raw
    FROM dbo.NashvilleHousing
),
parcel_address AS (
    SELECT parcel_id,
           MIN(UPPER(property_address_raw)) AS single_address,
           COUNT(DISTINCT UPPER(property_address_raw)) AS address_variants
    FROM normalized
    WHERE parcel_id IS NOT NULL AND property_address_raw IS NOT NULL
    GROUP BY parcel_id
),
resolved AS (
    SELECT n.*,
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
                END AS duplicate_rank
    FROM positions
)
SELECT transaction_id, parcel_id, sale_date, sale_price, legal_reference,
       property_address, address_status,
       CASE WHEN property_commas = 1 AND property_comma > 1
            THEN NULLIF(TRIM(LEFT(property_address, property_comma - 1)), '') END AS property_street,
       CASE WHEN property_commas = 1 AND property_comma > 1
            THEN NULLIF(TRIM(SUBSTRING(property_address, property_comma + 1, LEN(property_address))), '') END AS property_city,
       CASE WHEN owner_commas = 2 AND owner_second_comma > owner_first_comma + 1
            THEN NULLIF(TRIM(SUBSTRING(owner_address_raw, owner_first_comma + 1,
                                    owner_second_comma - owner_first_comma - 1)), '') END AS owner_city,
       CASE WHEN owner_commas = 2 AND owner_second_comma > owner_first_comma + 1
            THEN NULLIF(TRIM(SUBSTRING(owner_address_raw, owner_second_comma + 1,
                                    LEN(owner_address_raw))), '') END AS owner_state,
       sold_as_vacant,
       duplicate_rank,
       CASE WHEN duplicate_rank > 1 THEN 'Review duplicate'
            WHEN duplicate_rank IS NULL THEN 'Review incomplete key'
            ELSE 'Keep candidate' END AS transaction_status
INTO #HousingAudit
FROM ranked;
-- END AUDIT LOGIC

-- 1. Reconcile the source and candidate record population before any export.
SELECT COUNT(*) AS source_rows,
       SUM(CASE WHEN transaction_status = 'Keep candidate' THEN 1 ELSE 0 END) AS keep_candidates,
       SUM(CASE WHEN transaction_status = 'Review duplicate' THEN 1 ELSE 0 END) AS duplicate_candidates,
       SUM(CASE WHEN transaction_status = 'Review incomplete key' THEN 1 ELSE 0 END) AS incomplete_key_rows,
       SUM(CASE WHEN address_status = 'Filled from parcel' THEN 1 ELSE 0 END) AS filled_addresses,
       SUM(CASE WHEN address_status = 'Conflicting parcel addresses' THEN 1 ELSE 0 END) AS conflicting_addresses,
       SUM(CASE WHEN property_city IS NULL THEN 1 ELSE 0 END) AS missing_or_unparsed_city,
       SUM(CASE WHEN sold_as_vacant = 'Unknown' THEN 1 ELSE 0 END) AS unknown_vacancy
FROM #HousingAudit;

-- 2. Restrict inspection to records requiring review.
SELECT transaction_id, parcel_id, sale_date, sale_price, address_status,
       duplicate_rank, transaction_status
FROM #HousingAudit
WHERE transaction_status <> 'Keep candidate' OR property_city IS NULL
ORDER BY transaction_id;

-- 3. Candidate output; no source data changed. Incomplete keys are retained
-- separately in audit, and suspected duplicates are NOT deleted.
SELECT transaction_id, parcel_id, sale_date, sale_price, property_city,
       owner_city, owner_state, sold_as_vacant
FROM #HousingAudit
WHERE transaction_status = 'Keep candidate'
ORDER BY transaction_id;
