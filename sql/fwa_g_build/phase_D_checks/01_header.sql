-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql
-- =====================================================================
-- fwa_g_build : PHASE D - checks T1..T5, T10, T11 (playbook v2.5 §4) + schema card (§6.1)
-- Window : 2022-01-01 .. 2026-09-01 (excl)
-- Every check returns a number + status (PASS / WARN / FAIL). Read-only except D08 (schema card).
-- Table name note: playbook "fwa_g_edge_reports_to" was built as fwa_g_edge_hierarchy (edge_type REPORTS_TO).
-- =====================================================================
