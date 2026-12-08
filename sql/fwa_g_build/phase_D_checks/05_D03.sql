-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql




-- %sql
-- FWA-G-D03 | T3a: claim node count = scoped claims ; labelled subset = 64,374
-- sources : ga.fwa_g_node_claim, ga.claim_v0, ga.fwa_g_label
-- window  : 2022-01-01 .. 2026-09-01
-- reuses  : FWA-G-C02-CHK
-- run     : <date time>
SELECT (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim)              AS claim_nodes,
       (SELECT COUNT(DISTINCT claim_no) FROM abhi_bi_platform_prod.ga.claim_v0)      AS scoped_claims,
       (SELECT SUM(is_labelled) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim)      AS labelled_on_nodes,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_label)                   AS label_rows,
       (SELECT MIN(intimation_date) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim)  AS min_intimation,
       (SELECT MAX(intimation_date) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim)  AS max_intimation,
       CASE WHEN (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim)
                 = (SELECT COUNT(DISTINCT claim_no) FROM abhi_bi_platform_prod.ga.claim_v0)
             AND (SELECT SUM(is_labelled) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim) = 64374
            THEN 'PASS' ELSE 'FAIL' END AS t3_status;
