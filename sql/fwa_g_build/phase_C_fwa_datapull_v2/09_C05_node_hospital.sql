-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C05 | node table: hospitals (key = hospital_code)
-- sources : ga.claim_v0
-- reuses  : fwa_datapull FWA-PULL-01A hospital columns (Phase 3 ROHINI-first key NOT reused)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_hospital
USING DELTA AS
WITH h AS (
    SELECT hospital_code, intimation_date,
           NULLIF(TRIM(hospital_name), '')                     AS hospital_name,
           NULLIF(TRIM(rohini_claimtab_raw), '')               AS rohini,
           NULLIF(LOWER(TRIM(hospital_city_raw)), '')          AS city,
           NULLIF(LOWER(TRIM(hospital_state_raw)), '')         AS state,
           NULLIF(TRIM(CAST(hospital_pincode_raw AS STRING)), '') AS pincode
    FROM abhi_bi_platform_prod.ga.claim_v0
    WHERE hospital_code IS NOT NULL
),
top_val AS (   -- most frequent value per column (ties -> smallest value)
    SELECT hospital_code, col, val FROM (
        SELECT hospital_code, col, val,
               ROW_NUMBER() OVER (PARTITION BY hospital_code, col ORDER BY COUNT(*) DESC, val) AS rn
        FROM h LATERAL VIEW stack(5, 'name', hospital_name, 'rohini', rohini, 'city', city,
                                     'state', state, 'pincode', pincode) s AS col, val
        WHERE val IS NOT NULL
        GROUP BY hospital_code, col, val
    ) WHERE rn = 1
),
base AS (
    SELECT hospital_code, MIN(intimation_date) AS first_claim_date, COUNT(*) AS n_claims,
           COUNT(DISTINCT rohini) AS rohini_values                 -- audit
    FROM h GROUP BY hospital_code
)
SELECT concat('Hospital:', b.hospital_code) AS id,
       b.hospital_code,
       MAX(CASE WHEN t.col = 'name'    THEN t.val END) AS hospital_name,
       MAX(CASE WHEN t.col = 'rohini'  THEN t.val END) AS rohini,
       MAX(CASE WHEN t.col = 'city'    THEN t.val END) AS city,
       MAX(CASE WHEN t.col = 'state'   THEN t.val END) AS state,
       MAX(CASE WHEN t.col = 'pincode' THEN t.val END) AS pincode,
       b.first_claim_date, b.n_claims, b.rohini_values
FROM base b LEFT JOIN top_val t ON b.hospital_code = t.hospital_code
GROUP BY b.hospital_code, b.first_claim_date, b.n_claims, b.rohini_values;
