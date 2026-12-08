-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C19 | node table: managers + FLS (salesperson nodes, key = role-scoped code)
-- sources : ga.fwa_g_term_hierarchy_v0
-- id uses role prefix so an RM code and an AM code never collide.
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_manager
USING DELTA AS
WITH nm AS (   -- most frequent name per (role, code)
    SELECT role, code, name FROM (
        SELECT role, code, name,
               ROW_NUMBER() OVER (PARTITION BY role, code ORDER BY COUNT(*) DESC, name) AS rn
        FROM abhi_bi_platform_prod.ga.fwa_g_term_hierarchy_v0
        WHERE name IS NOT NULL
        GROUP BY role, code, name
    ) WHERE rn = 1
)
SELECT concat('SalesPerson:', h.role, ':', h.code) AS id,
       h.code, h.role,
       nm.name,
       MIN(h.level_rank) AS level_rank,
       concat_ws(',', array_sort(collect_set(h.sheet))) AS sheets,
       MIN(h.issue_date) AS first_seen_date,
       MAX(h.issue_date) AS last_seen_date,
       COUNT(DISTINCT h.term_id) AS n_claim_linked_terms,
       COUNT(DISTINCT h.name) AS name_values                       -- audit
FROM abhi_bi_platform_prod.ga.fwa_g_term_hierarchy_v0 h
LEFT JOIN nm ON h.role = nm.role AND h.code = nm.code
GROUP BY h.role, h.code, nm.name;
