-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql
-- =====================================================================
-- fwa_g_build : enrichment cells for claim / policy / customer / agent side
-- Reuses fwa_datapull (claim_v0, policy_v0, member_v0, agent_v0).
-- Writes ONLY new fwa_g_* tables. Nothing in claim_v0/policy_v0/... is altered.
-- Window: 2022-01-01 .. 2026-09-01 (excl)  -> ga.fwa_pull_params_v0
-- Run order: B00 -> B01 -> C01 -> B02 -> B03 -> B04 -> C02 -> C03 -> B05 -> C04 -> B06 -> B07
-- Lines marked [VERIFY] depend on B00 output.
-- =====================================================================
