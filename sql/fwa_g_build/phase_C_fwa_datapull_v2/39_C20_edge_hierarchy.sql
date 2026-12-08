-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C20 | edges: PolicyTerm -> lowest level (FLS) and child -> parent (REPORTS_TO)
-- sources : ga.fwa_g_term_hierarchy_v0
-- Parent = next filled level up within the sheet (skips blank levels, e.g. Agency RM 12% fill).
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy
USING DELTA AS
WITH h AS (
    SELECT term_id, issue_date, sheet, level_rank, role, code,
           LAG(role) OVER (PARTITION BY term_id ORDER BY level_rank) AS parent_role,
           LAG(code) OVER (PARTITION BY term_id ORDER BY level_rank) AS parent_code,
           MAX(level_rank) OVER (PARTITION BY term_id) AS lowest_rank
    FROM abhi_bi_platform_prod.ga.fwa_g_term_hierarchy_v0
),
policy_edge AS (
    SELECT term_id AS src, concat('SalesPerson:', role, ':', code) AS dst,
           concat('POLICY_', role) AS edge_type, issue_date AS event_date, sheet,
           1 AS n_terms, issue_date AS last_date
    FROM h WHERE level_rank = lowest_rank
),
reports AS (
    SELECT concat('SalesPerson:', role, ':', code) AS src,
           concat('SalesPerson:', parent_role, ':', parent_code) AS dst,
           'REPORTS_TO' AS edge_type, MIN(issue_date) AS event_date, MIN(sheet) AS sheet,
           COUNT(DISTINCT term_id) AS n_terms, MAX(issue_date) AS last_date
    FROM h WHERE parent_code IS NOT NULL
    GROUP BY 1, 2
)
SELECT * FROM policy_edge
UNION ALL
SELECT * FROM reports;
-- event_date = first issue date seen; last_date = last. Hierarchy = current mapping (B07), not issuance-stamped.
