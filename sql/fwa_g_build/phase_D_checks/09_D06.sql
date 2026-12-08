-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql


-- %sql
-- FWA-G-D06 | T5a: degree distributions (claims per hospital / member / policy term; policies per seller / FLS)
-- sources : edge tables
-- run     : <date time>
WITH d AS (
          SELECT 'claims_per_hospital' AS metric, dst AS node, COUNT(*) AS deg FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital GROUP BY dst
UNION ALL SELECT 'claims_per_member',      dst, COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member   GROUP BY dst
UNION ALL SELECT 'claims_per_policy_term', dst, COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy   GROUP BY dst
UNION ALL SELECT 'policies_per_agent',     dst, COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller  GROUP BY dst
UNION ALL SELECT 'policies_per_fls',       dst, COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy
          WHERE edge_type = 'POLICY_FLS' GROUP BY dst
UNION ALL SELECT 'issued_terms_per_agent', seller_code, SUM(n_policy_terms_issued) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure GROUP BY seller_code
)
SELECT metric, COUNT(*) AS nodes,
       PERCENTILE_APPROX(deg, 0.5)  AS p50,
       PERCENTILE_APPROX(deg, 0.9)  AS p90,
       PERCENTILE_APPROX(deg, 0.99) AS p99,
       MAX(deg) AS max_deg
FROM d GROUP BY metric ORDER BY metric;
