-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D0_adhoc_before_D), copied as run.

-- FWA-G-D00b | BMI out-of-range by age band
SELECT CASE WHEN c.age_candidate < 18 THEN '<18' ELSE '18+' END AS age_band,
       COUNT(*) AS claims,
       COUNT_IF(b.bmi_first < 10 OR b.bmi_first > 70) AS bmi_out_of_range
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c
JOIN abhi_bi_platform_prod.ga.fwa_g_member_bmi b
  ON c.matched_policy_id = b.policy_id AND c.member_code = b.member_code
WHERE c.is_labelled = 1
GROUP BY 1;
-- result: <18 6,254 / 355 ; 18+ 58,107 / 2,569
