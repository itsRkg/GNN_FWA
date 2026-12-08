-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql
-- %sql
-- FWA-G-D07b | T5c: top 20 sellers by claim-linked policy terms (codes + channel only; seller names are personal - rule 6)
SELECT s.code AS agent_code, s.new_channel, s.sub_channel,
       COUNT(*) AS claim_linked_terms,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller e
JOIN abhi_bi_platform_prod.ga.fwa_g_node_salesperson s ON e.dst = s.id
GROUP BY 1, 2, 3 ORDER BY claim_linked_terms DESC LIMIT 20;
-- Read: codes like 0 / NA / DIRECT / house codes in the top 20 = dummy sellers (P-7) -> list in ASK.
