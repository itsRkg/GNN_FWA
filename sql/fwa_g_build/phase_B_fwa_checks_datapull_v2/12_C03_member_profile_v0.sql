-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.



%sql
-- =====================================================================
-- 3. CUSTOMER SIDE : member grain, current profile + health version dates
-- =====================================================================




-- CHECK_ID: FWA-G-C03 | Member profile: gender/occupation (dim_customer) + PED/chronic (dim_customer_health)
-- sources : ga.member_v0, ga.claim_v0, silver.dim_customer, silver.dim_customer_health
-- reuses  : user's active_base query, changed: roster = member_v0 (policy_id + member_code), not mapping_key_data on policy_number
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_member_profile_v0
USING DELTA AS
WITH roster AS (            -- every insured member on a term that has a scoped claim
    SELECT DISTINCT m.policy_id, m.member_code
    FROM abhi_bi_platform_prod.ga.member_v0 m
    INNER JOIN (SELECT DISTINCT matched_policy_id AS policy_id
                FROM abhi_bi_platform_prod.ga.claim_v0
                WHERE matched_policy_id IS NOT NULL) t
        ON m.policy_id = t.policy_id
),
cust AS (
    SELECT NULLIF(UPPER(TRIM(CAST(d.customer_code AS STRING))), '') AS member_code,
           COUNT(*) AS current_rows,
           COUNT(DISTINCT NULLIF(UPPER(TRIM(d.gender)), '')) AS gender_values,
           MAX(NULLIF(UPPER(TRIM(d.gender)), ''))            AS gender,
           MAX(d.occupation_description)                     AS occupation_description,
           MAX(d.marital_status_description)                 AS marital_status_description,
           MAX(d.annual_income)                              AS annual_income
    FROM abhi_data_platform_prod.silver.dim_customer d
    WHERE d.meta_is_current = TRUE
    GROUP BY 1
),
health_cur AS (             -- [VERIFY] customer_code exists in dim_customer_health (B00)
    SELECT TRY_CAST(h.policy_id AS BIGINT) AS policy_id,
           NULLIF(UPPER(TRIM(CAST(h.customer_code AS STRING))), '') AS member_code,
           concat_ws(', ', array_sort(collect_set(NULLIF(TRIM(h.pre_existing_disease), '')))) AS pre_existing_disease,
           concat_ws(', ', array_sort(collect_set(NULLIF(TRIM(h.chronic_disease_type), '')))) AS chronic_disease_type
    FROM abhi_data_platform_prod.silver.dim_customer_health h
    WHERE h.meta_is_current = TRUE
    GROUP BY 1, 2
),
health_ver AS (             -- all versions: when was health data first written? (M-2 leak check)
    SELECT TRY_CAST(h.policy_id AS BIGINT) AS policy_id,
           NULLIF(UPPER(TRIM(CAST(h.customer_code AS STRING))), '') AS member_code,
           COUNT(*)            AS health_versions,
           MIN(h.meta_load_ts) AS health_first_version_ts   -- [VERIFY] meta timestamp column name
    FROM abhi_data_platform_prod.silver.dim_customer_health h
    GROUP BY 1, 2
)
SELECT r.policy_id, r.member_code,
       c.gender, c.gender_values,                               -- issuance
       c.occupation_description, c.marital_status_description, c.annual_income,
       h.pre_existing_disease, h.chronic_disease_type,          -- use only if written before term start
       v.health_versions, v.health_first_version_ts,            -- audit
       COALESCE(c.current_rows, 0) AS customer_current_rows      -- audit
FROM roster r
LEFT JOIN cust c       ON r.member_code = c.member_code
LEFT JOIN health_cur h ON r.policy_id = h.policy_id AND r.member_code = h.member_code
LEFT JOIN health_ver v ON r.policy_id = v.policy_id AND r.member_code = v.member_code;
