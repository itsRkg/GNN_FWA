-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql


-- %sql
-- FWA-G-D02b | FIX for T2: add claim members that are not on any resolved policy-term roster
-- sources : ga.fwa_g_node_member, ga.fwa_g_node_claim, ga.fwa_g_member_profile_v0, ga.fwa_g_member_city_v0
-- window  : n/a
-- reuses  : FWA-G-C04 columns; member_dob_status = 'NOT_ON_ROSTER' marks the added rows
-- run     : <date time>
INSERT INTO abhi_bi_platform_prod.ga.fwa_g_node_member (id, member_code, gender, member_dob_status, customer_city, customer_state, gender_values)
SELECT concat('Member:', c.member_code) AS id,
       c.member_code,
       MAX(g.gender), 'NOT_ON_ROSTER', MAX(ct.customer_city), MAX(ct.customer_state), MAX(g.gender_values)
FROM (SELECT DISTINCT member_code FROM abhi_bi_platform_prod.ga.fwa_g_node_claim WHERE member_code IS NOT NULL) c
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_member m ON m.member_code = c.member_code
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_member_profile_v0 g ON g.member_code = c.member_code
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_member_city_v0   ct ON ct.member_code = c.member_code
WHERE m.member_code IS NULL
GROUP BY c.member_code;
-- Column list must match fwa_g_node_member; if INSERT errors on columns, run DESCRIBE and align.
-- Expect ~174 rows inserted (fewer if claims share a member). Re-run D01 (T1) and D02 (T2).
