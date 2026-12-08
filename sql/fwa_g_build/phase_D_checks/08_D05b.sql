-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql


-- %sql
-- FWA-G-D05b | T4 detail: are the 0-edge claims labelled? (by label)
SELECT l.y,
       COUNT_IF(c.member_code IS NULL)       AS no_member,
       COUNT_IF(c.matched_policy_id IS NULL) AS no_policy_term,
       COUNT_IF(c.hospital_code IS NULL)     AS no_hospital
FROM abhi_bi_platform_prod.ga.fwa_g_label l
JOIN abhi_bi_platform_prod.ga.fwa_g_node_claim c ON l.claim_no = c.claim_no
GROUP BY l.y ORDER BY l.y;
