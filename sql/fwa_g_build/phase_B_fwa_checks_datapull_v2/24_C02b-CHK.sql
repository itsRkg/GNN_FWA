-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql


-- %sql
-- CHECK_ID: FWA-G-C02b-CHK | Grain + how often members disagree
SELECT COUNT(*) AS rows, COUNT(DISTINCT policy_id) AS policies,
       ROUND(100 * COUNT(policy_city) / COUNT(*), 2) AS policy_city_fill_pct,
       COUNT_IF(distinct_member_cities > 1)          AS policies_members_in_diff_cities
FROM abhi_bi_platform_prod.ga.fwa_g_policy_city_v0;
-- Expect rows = policies.
