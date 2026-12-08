-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C04 | node table: members on terms with a scoped claim
-- sources : ga.member_v0, ga.fwa_g_node_policy_term, ga.fwa_g_member_profile_v0, ga.fwa_g_member_city_v0
-- reuses  : fwa_datapull FWA-PULL-03 ; phase_3 member_dob_status rule ; fwa_checks_datapull_v2 C03 / C02
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_member
USING DELTA AS
WITH r AS (
    SELECT m.member_code,
           MAX(m.dob_values)                                    AS dob_values,
           COUNT_IF(m.birth_date IS NOT NULL)                   AS rows_with_dob
    FROM abhi_bi_platform_prod.ga.member_v0 m
    JOIN (SELECT DISTINCT policy_id FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) t
      ON m.policy_id = t.policy_id
    GROUP BY m.member_code
),
g AS (
    SELECT member_code, MAX(gender) AS gender, MAX(gender_values) AS gender_values
    FROM abhi_bi_platform_prod.ga.fwa_g_member_profile_v0
    GROUP BY member_code
),
city AS (
    SELECT member_code, MAX(customer_city) AS customer_city, MAX(customer_state) AS customer_state
    FROM abhi_bi_platform_prod.ga.fwa_g_member_city_v0
    GROUP BY member_code          -- address is per customer_code, same on every policy
)
SELECT concat('Member:', r.member_code) AS id,
       r.member_code,
       g.gender,                                                   -- issuance
       CASE WHEN r.dob_values > 1 THEN 'CONFLICT'
            WHEN r.rows_with_dob = 0 THEN 'MISSING' ELSE 'OK' END AS member_dob_status,
       city.customer_city, city.customer_state,                    -- current address
       g.gender_values                                             -- audit
FROM r
LEFT JOIN g    ON r.member_code = g.member_code
LEFT JOIN city ON r.member_code = city.member_code;
