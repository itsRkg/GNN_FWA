-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql




-- %sql
-- FWA-G-D07a | T5b: top 20 hospitals by scoped claims (code + name; hospital names are not personal data)
SELECT h.hospital_code, h.hospital_name, h.city, h.state, COUNT(*) AS claims,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital e
JOIN abhi_bi_platform_prod.ga.fwa_g_node_hospital h ON e.dst = h.id
GROUP BY 1, 2, 3, 4 ORDER BY claims DESC LIMIT 20;
