-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql


-- %sql
-- CHECK_ID: FWA-G-C02-CHK | Grain + fill, and fill on labelled claims by label
SELECT 'all_members' AS scope, NULL AS y,
       COUNT(*) AS rows, COUNT(DISTINCT policy_id, member_code) AS keys,
       COUNT_IF(address_found) AS address_found,
       ROUND(100 * COUNT(customer_city) / COUNT(*), 2) AS city_fill_pct,
       COUNT_IF(city_values > 1) AS city_conflicts
FROM abhi_bi_platform_prod.ga.fwa_g_member_city_v0
UNION ALL
SELECT 'labelled_claims', s.discrepancy_label,
       COUNT(*), COUNT(DISTINCT s.claim_no),
       COUNT_IF(c.address_found),
       ROUND(100 * COUNT(c.customer_city) / COUNT(*), 2),
       COUNT_IF(c.city_values > 1)
FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_member_city_v0 c
  ON s.policy_id = c.policy_id
 AND UPPER(TRIM(CAST(s.member_code AS STRING))) = c.member_code
GROUP BY s.discrepancy_label
ORDER BY scope, y;
-- Expect all_members: rows = keys. labelled_claims: rows = keys (one row per claim).
