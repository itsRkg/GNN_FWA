-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql
-- =====================================================================
-- fwa_g_build : PHASE C add-on (C17..C24) - run AFTER C01..C16 (all passed)
--   1. Manager hierarchy (SHEET_CONFIGS, approved)      -> C17..C20
--   2. Branch code + branch_name from NOC              -> C21..C22
--   3. Member-level BMI (dim_customer_health.bmi)       -> C23..C24
-- Writes only ga.fwa_g_*. Join key to NOC = policy_id (policy_id is unique per
-- term in fwa_g_node_policy_term: C11 edges = distinct pairs).
-- =====================================================================
