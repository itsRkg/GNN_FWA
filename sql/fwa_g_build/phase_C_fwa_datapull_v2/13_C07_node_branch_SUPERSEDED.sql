-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.
-- STATUS: ran fine, but superseded by C21 (hand-back). Kept for the record.

%sql


-- %sql
-- FWA-G-C07 | node table: branch
-- sources : ga.policy_v0
-- reuses  : new (branch name / city NOT FOUND in pulled columns; ASK)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_branch
USING DELTA AS
SELECT concat('Branch:', b) AS id, b AS branch_code,
       MIN(issue_date) AS first_seen_date, COUNT(*) AS n_policy_terms
FROM (SELECT NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '') AS b, issue_date
      FROM abhi_bi_platform_prod.ga.policy_v0
      WHERE issued_in_pilot OR referenced_by_pilot_claim)
WHERE b IS NOT NULL
GROUP BY b;


-- %sql
-- FWA-G-C07-CHK
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids FROM abhi_bi_platform_prod.ga.fwa_g_node_branch;
