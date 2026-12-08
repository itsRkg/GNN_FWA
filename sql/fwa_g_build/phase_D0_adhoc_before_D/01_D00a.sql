-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D0_adhoc_before_D), copied as run.

-- FWA-G-D00a | PED: does the value change across versions? (by label)
WITH v AS (
  SELECT member_code, policy_id,
         COUNT(DISTINCT pre_existing_disease) AS ped_values,
         MAX(CASE WHEN meta_is_current THEN pre_existing_disease END) AS ped_current,
         MIN_BY(pre_existing_disease, updated_at) AS ped_first
  FROM abhi_bi_platform_prod.ga.fwa_g_member_health_versions
  GROUP BY 1, 2)
SELECT l.y, COUNT(*) AS claims,
       COUNT_IF(v.ped_values > 1) AS ped_changed,
       COUNT_IF(v.ped_first IS NULL AND v.ped_current IS NOT NULL) AS ped_added_later
FROM abhi_bi_platform_prod.ga.fwa_g_label l
JOIN abhi_bi_platform_prod.ga.fwa_g_node_claim c ON l.claim_no = c.claim_no
LEFT JOIN v ON c.matched_policy_id = v.policy_id AND c.member_code = v.member_code
GROUP BY l.y ORDER BY l.y;
-- result: y=0 36,510 / 375 / 560 ; y=1 27,864 / 748 / 857
