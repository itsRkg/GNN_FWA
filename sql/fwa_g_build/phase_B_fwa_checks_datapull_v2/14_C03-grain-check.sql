-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql
--Separate grain check:
SELECT COUNT(*), COUNT(DISTINCT policy_id, member_code) FROM abhi_bi_platform_prod.ga.fwa_g_member_profile_v0;
