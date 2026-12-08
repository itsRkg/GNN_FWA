-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.
-- STATUS: ran fine, but superseded by the second B04 (hand-back). Kept for the record.

%sql


-- %sql
-- CHECK_ID: FWA-G-B04 | P-4: vw_noc_ssrs city - grain and what "city" means
-- sources : policy_mart.vw_noc_ssrs, gold.net_off_cancellation, ga.policy_v0
WITH ssrs AS (
    SELECT NULLIF(UPPER(TRIM(CAST(policy_number AS STRING))), '') AS policy_number,
           COUNT(*) AS ssrs_rows,
           COUNT(DISTINCT NULLIF(UPPER(TRIM(city)), '')) AS city_values,
           MAX(NULLIF(UPPER(TRIM(city)), '')) AS ssrs_city
    FROM abhi_bi_platform_prod.policy_mart.vw_noc_ssrs
    GROUP BY 1
),
noc_cust AS (
    SELECT NULLIF(UPPER(TRIM(CAST(policy_number AS STRING))), '') AS policy_number,
           MAX(NULLIF(UPPER(TRIM(permanent_city_name)), '')) AS permanent_city
    FROM abhi_data_platform_prod.gold.net_off_cancellation
    GROUP BY 1
),
pol AS (SELECT DISTINCT policy_number FROM abhi_bi_platform_prod.ga.policy_v0 WHERE referenced_by_pilot_claim)
SELECT COUNT(*) AS claim_linked_policy_numbers,
       COUNT_IF(s.policy_number IS NOT NULL) AS found_in_ssrs,
       COUNT_IF(s.ssrs_rows > 1)             AS multi_rows_in_ssrs,
       COUNT_IF(s.city_values > 1)           AS multi_city_values,
       COUNT_IF(s.ssrs_city IS NOT NULL)     AS city_filled,
       COUNT(DISTINCT s.ssrs_city)           AS distinct_cities,
       COUNT_IF(s.ssrs_city = n.permanent_city) AS ssrs_city_equals_customer_permanent_city
FROM pol p
LEFT JOIN ssrs s     ON p.policy_number = s.policy_number
LEFT JOIN noc_cust n ON p.policy_number = n.policy_number;
-- Read: if ssrs_city ~= permanent_city for most policies, it is CUSTOMER city, not sourcing city -> ASK.
