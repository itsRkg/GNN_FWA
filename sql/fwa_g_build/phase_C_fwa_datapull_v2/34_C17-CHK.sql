-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C17-CHK | one row per policy_id ; match + conflicts
SELECT COUNT(*) AS rows, COUNT(DISTINCT policy_id) AS policy_ids,
       COUNT_IF(noc_rows = 0) AS not_in_noc,
       COUNT_IF(noc_rows > 1) AS multi_noc_rows,
       COUNT_IF(branch_name_values > 1) AS branch_name_conflicts,
       COUNT_IF(rm_name_values > 1)     AS rm_name_conflicts,
       ROUND(100 * COUNT(branch_name) / COUNT(*), 2)     AS branch_name_fill_pct,
       ROUND(100 * COUNT(current_rm_name) / COUNT(*), 2) AS rm_name_fill_pct
FROM abhi_bi_platform_prod.ga.fwa_g_noc_names_v0;
-- Expect rows = policy_ids = 303,543. Conflicts > 0 -> MAX() picked one; report count.
