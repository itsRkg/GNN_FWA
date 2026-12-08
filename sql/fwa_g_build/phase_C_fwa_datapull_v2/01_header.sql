-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql
-- =====================================================================
-- fwa_g_build : PHASE C - raw graph-ready tables (playbook v2.5 §3)
-- Window   : 2022-01-01 .. 2026-09-01 (excl)   -> ga.fwa_pull_params_v0
-- Writes   : only abhi_bi_platform_prod.ga.fwa_g_*  (Phase 3 tables untouched)
-- Decisions applied (8 Dec):
--   * approved amount + bill-head breakdown + outcome columns  -> NOT pulled
--   * total_claimed_amount kept as-is (zero/negative handled later, flag only)
--   * PED / chronic kept in side table fwa_g_member_health_versions (not on nodes)
--   * hospital key = hospital_code ; city = dim_customer_address (fwa_g_member_city_v0)
--   * salesperson = agents only (managers after Risheek's OK on the map)
-- Run order: C01 .. C16, each followed by its -CHK cell.
-- =====================================================================
