-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- FWA-G-C01 | side table: label (labelled scope only)
-- sources : ga.fwa_scope_claim_v1, ga.fwa_label_audit_v0
-- window  : 2022-01-01 .. 2026-09-01
-- reuses  : fwa_datapull FWA-PULL-05 (precedence) + FWA-SCOPE-01 (scope)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_label
USING DELTA AS
SELECT s.claim_no,
       CAST(l.discrepancy_label AS INT) AS y,
       l.selected_label_source,
       l.label_resolution_status,
       l.valid_sources_disagree
FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s
JOIN abhi_bi_platform_prod.ga.fwa_label_audit_v0 l ON s.claim_no = l.claim_no;
