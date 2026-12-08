-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C21 | node table: branch (REPLACES C07) - branch_code + branch_name from NOC
-- sources : ga.policy_v0, ga.fwa_g_noc_names_v0
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_branch
USING DELTA AS
WITH b AS (
    SELECT NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '') AS branch_code, issue_date
    FROM abhi_bi_platform_prod.ga.policy_v0
    WHERE issued_in_pilot OR referenced_by_pilot_claim
),
nm AS (
    SELECT branch_code, branch_name FROM (
        SELECT branch_code, branch_name,
               ROW_NUMBER() OVER (PARTITION BY branch_code ORDER BY COUNT(*) DESC, branch_name) AS rn
        FROM abhi_bi_platform_prod.ga.fwa_g_noc_names_v0
        WHERE branch_code IS NOT NULL AND branch_name IS NOT NULL
        GROUP BY branch_code, branch_name
    ) WHERE rn = 1
)
SELECT concat('Branch:', b.branch_code) AS id, b.branch_code, nm.branch_name,
       MIN(b.issue_date) AS first_seen_date, COUNT(*) AS n_policy_terms
FROM b LEFT JOIN nm ON b.branch_code = nm.branch_code
WHERE b.branch_code IS NOT NULL
GROUP BY b.branch_code, nm.branch_name;
