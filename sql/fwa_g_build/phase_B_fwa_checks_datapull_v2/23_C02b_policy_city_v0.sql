-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql


-- %sql
-- CHECK_ID: FWA-G-C02b | Policy-term city: one city only if every member on the term shares it
-- sources : ga.fwa_g_member_city_v0
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_policy_city_v0
USING DELTA AS
SELECT policy_id,
       CASE WHEN COUNT(DISTINCT customer_city)  = 1 THEN MAX(customer_city)  END AS policy_city,
       CASE WHEN COUNT(DISTINCT customer_state) = 1 THEN MAX(customer_state) END AS policy_state,
       COUNT(*)                      AS members,
       COUNT(customer_city)          AS members_with_city,
       COUNT(DISTINCT customer_city) AS distinct_member_cities   -- audit: >1 = family split across cities
FROM abhi_bi_platform_prod.ga.fwa_g_member_city_v0
GROUP BY policy_id;
