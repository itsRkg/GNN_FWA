-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C06 | node table: salesperson - AGENTS ONLY (managers after map OK)
-- sources : ga.policy_v0 (issuance rows from 2022 + claim-linked terms)
-- reuses  : fwa_datapull FWA-PULL-02 agent_code normalisation
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_salesperson
USING DELTA AS
WITH p AS (
    SELECT agent_code, issue_date, new_channel, sub_channel
    FROM abhi_bi_platform_prod.ga.policy_v0
    WHERE agent_code IS NOT NULL
      AND (issued_in_pilot OR referenced_by_pilot_claim)
),
ch AS (   -- most frequent channel per agent
    SELECT agent_code, new_channel, sub_channel FROM (
        SELECT agent_code, new_channel, sub_channel,
               ROW_NUMBER() OVER (PARTITION BY agent_code ORDER BY COUNT(*) DESC, new_channel, sub_channel) AS rn
        FROM p GROUP BY agent_code, new_channel, sub_channel
    ) WHERE rn = 1
)
SELECT concat('SalesPerson:', p.agent_code) AS id,
       p.agent_code AS code,
       'AGENT' AS role,
       ch.new_channel, ch.sub_channel,
       CAST(NULL AS STRING) AS name,                  -- NOT FOUND in policy_v0; ASK
       TRUE AS is_agent,
       'CODE' AS key_type,
       MIN(p.issue_date) AS first_seen_date,
       MAX(p.issue_date) AS last_seen_date,
       COUNT(DISTINCT p.new_channel) AS channel_values   -- audit
FROM p JOIN ch ON p.agent_code = ch.agent_code
GROUP BY p.agent_code, ch.new_channel, ch.sub_channel;
