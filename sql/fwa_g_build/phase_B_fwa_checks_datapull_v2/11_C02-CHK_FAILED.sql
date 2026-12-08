-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.
-- STATUS: FAILED on Databricks: [TABLE_OR_VIEW_NOT_FOUND] The table or view `abhi_bi_platform_prod`.`ga`.`fwa_g_policy_geo_v0` cannot be found. Verify the spelling and correctness of the schema and catalog.
-- Superseded; kept for the record only. Do not re-run.

%sql


-- CHECK_ID: FWA-G-C02-CHK | One row per term + fill
SELECT COUNT(*) AS rows,
       COUNT(DISTINCT policy_number, policy_id, term_start, term_end) AS terms,
       ROUND(100 * COUNT(ssrs_city) / COUNT(*), 2)     AS ssrs_city_fill_pct,
       ROUND(100 * COUNT(customer_city) / COUNT(*), 2) AS customer_city_fill_pct,
       COUNT_IF(ssrs_city_values > 1)     AS ssrs_city_conflicts,
       COUNT_IF(customer_city_values > 1) AS customer_city_conflicts
FROM abhi_bi_platform_prod.ga.fwa_g_policy_geo_v0;
-- Expect rows = terms = 4,187,528
