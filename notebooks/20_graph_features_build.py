# Databricks notebook source
# MAGIC %md
# MAGIC # 20 · Graph features (time-safe) — cells FWA-G-F00 … F04
# MAGIC
# MAGIC **What this builds.** One row per scoped claim (expected 432,140) describing the claim's neighbourhood in the
# MAGIC `fwa_g` graph: its **member**, **policy term**, **hospital**, **agent**, **agent × hospital pair**, the
# MAGIC **sales hierarchy** (lowest filled level `h0`, next level up `h1`, next `h2`) and the **branch**.
# MAGIC
# MAGIC **Time rule (no leaks).** A claim only sees
# MAGIC 1. claims intimated on an **earlier day** at the same entity (structure, no labels needed), and
# MAGIC 2. labels whose **label-known date** is on an earlier day. Label-known date = `dod + 10 days`,
# MAGIC    fallback `intimation + 10 days` (**assumption A25**, write it on every result).
# MAGIC 3. `*_prek` columns use **only labels of claims intimated before `KNOW_CUT` (2024-03-01)**. They drive the
# MAGIC    "memory test" in notebook 21 (knowledge frozen at Feb 2024, tested on 2025–26 claims).
# MAGIC
# MAGIC **Reads:** `fwa_g_node_claim`, `fwa_g_edge_claim_policy`, `fwa_g_node_policy_term`, `fwa_g_term_hierarchy_v0`,
# MAGIC `fwa_g_label`, `fwa_g_edge_claim_same_stay`, `fwa_g_seller_exposure`.
# MAGIC **Writes (new tables only):** `fwa_g_claim_ctx`, `fwa_g_entity_asof`, `fwa_g_feat_graph_v0`.
# MAGIC
# MAGIC Run the cells in order. Each build cell is followed by a `-CHK` cell; paste the CHK outputs into the hand-back.

# COMMAND ----------

# FWA-G-F00 | parameters + helper (change values only here)
CAT = "abhi_bi_platform_prod.ga"

LABEL_LAG_DAYS = 10            # A25: label known = dod + 10 days (fallback intimation + 10)
KNOW_CUT = "2024-03-01"        # memory test: *_prek columns use labels of claims intimated before this date only
HOUSE_MIN_TERMS = 1000         # agent codes with >= this many claim-linked terms = channel / house code (P-7, ASK 7)
AGGREGATOR_HOSPITALS = [       # hand-back §6 finding 3 / ASK 8: platform codes, not hospitals
    "OP2290157118", "OP2286680358", "HS2396214018", "OP2285987280",
]
MIN_N = 5                      # a share / ratio is computed only when the entity has >= MIN_N earlier claims
SHRINK_M, SHRINK_P0 = 10, 0.40 # [CHOICE] shrunk rate = (pos + M*P0) / (labelled + M); fixed prior, not fitted

# entity type -> column prefix in fwa_g_feat_graph_v0
ETYPES = {
    "MEMBER": "mem", "POLICY_TERM": "term", "HOSPITAL": "hosp", "AGENT": "agt", "AGENT_HOSPITAL": "pair",
    "HIER_L0": "h0", "HIER_L1": "h1", "HIER_L2": "h2", "BRANCH": "br",
}
METRICS = ["n_prior", "n_365", "n_90", "early90_365", "nb_365",
           "lab_known", "pos_known", "lab_prek", "pos_prek", "days_since_prev"]


def write_table(query_or_df, name):
    """Write a SELECT (string) or DataFrame to CAT.name (overwrite). Delta is the Databricks default format."""
    df = spark.sql(query_or_df) if isinstance(query_or_df, str) else query_or_df
    df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{CAT}.{name}")
    n = spark.table(f"{CAT}.{name}").count()
    print(f"{CAT}.{name}: {n:,} rows")
    return n


AGG_SQL_LIST = ", ".join(f"'{h}'" for h in AGGREGATOR_HOSPITALS)
print("parameters set:", CAT, "| lag", LABEL_LAG_DAYS, "| know cut", KNOW_CUT, "| house >=", HOUSE_MIN_TERMS)

# COMMAND ----------

# FWA-G-F01 | claim context: one row per claim with its keys in every relation, timing flags and label
# sources : fwa_g_node_claim, fwa_g_edge_claim_policy, fwa_g_node_policy_term, fwa_g_term_hierarchy_v0, fwa_g_label
F01_SQL = f"""
WITH c AS (
    SELECT id AS claim_id, claim_no,
           TRY_CAST(intimation_date AS DATE) AS t,
           TRY_CAST(doa AS DATE)             AS doa,
           TRY_CAST(dod AS DATE)             AS dod,
           TRY_CAST(expected_doa AS DATE)    AS expected_doa,
           TRY_CAST(expected_dod AS DATE)    AS expected_dod,
           CAST(member_code AS STRING)       AS member_code,     -- same raw value as the edge tables (C08)
           CAST(hospital_code AS STRING)     AS hospital_code,   -- same raw value as the edge tables (C10)
           is_labelled
    FROM {CAT}.fwa_g_node_claim
),
cp AS (SELECT src AS claim_id, dst AS term_id FROM {CAT}.fwa_g_edge_claim_policy),
pt AS (
    SELECT id AS term_id, policy_id,
           TRY_CAST(term_start AS DATE) AS term_start,
           TRY_CAST(issue_date AS DATE) AS issue_date,
           business_type, new_channel, sub_channel,
           CAST(agent_code AS STRING) AS agent_code,
           NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '') AS branch_code
    FROM {CAT}.fwa_g_node_policy_term
),
seller_size AS (
    SELECT agent_code, COUNT(*) AS claim_linked_terms FROM pt WHERE agent_code IS NOT NULL GROUP BY agent_code
),
th AS (   -- lowest filled level of the sales chain = h0, next filled level up = h1, next = h2
    SELECT term_id,
           MAX(CASE WHEN rk = 1 THEN concat(role, ':', code) END) AS h0,
           MAX(CASE WHEN rk = 2 THEN concat(role, ':', code) END) AS h1,
           MAX(CASE WHEN rk = 3 THEN concat(role, ':', code) END) AS h2,
           MAX(sheet) AS sheet
    FROM (SELECT term_id, sheet, role, CAST(code AS STRING) AS code,
                 ROW_NUMBER() OVER (PARTITION BY term_id ORDER BY level_rank DESC) AS rk
          FROM {CAT}.fwa_g_term_hierarchy_v0
          WHERE code IS NOT NULL)
    GROUP BY term_id
)
SELECT c.claim_id, c.claim_no, c.t, date_format(c.t, 'yyyy-MM') AS t_month,
       c.doa, c.dod, c.expected_doa, c.expected_dod, c.member_code, c.hospital_code, c.is_labelled,
       cp.term_id, pt.policy_id, pt.term_start, pt.issue_date, pt.business_type, pt.new_channel, pt.sub_channel,
       pt.agent_code, pt.branch_code,
       COALESCE(ss.claim_linked_terms >= {HOUSE_MIN_TERMS}, FALSE)   AS is_house_seller,
       COALESCE(c.hospital_code IN ({AGG_SQL_LIST}), FALSE)          AS is_aggregator_hospital,
       th.h0, th.h1, th.h2, th.sheet,
       DATEDIFF(c.t, pt.term_start)                                  AS days_from_term_start,
       CASE WHEN DATEDIFF(c.t, pt.term_start) BETWEEN 0 AND 90 THEN 1 ELSE 0 END AS early90,
       CASE WHEN UPPER(TRIM(pt.business_type)) LIKE 'NEW%'
              OR UPPER(TRIM(pt.business_type)) LIKE '%FRESH%' THEN 1 ELSE 0 END AS is_new_business,  -- [ASSUMPTION] see F01-CHK ('%NEW%' would also match 'RENEWAL')
       CASE WHEN c.expected_doa > c.t THEN 1 ELSE 0 END                         AS planned,
       l.y, l.selected_label_source,
       CASE WHEN l.y IS NOT NULL THEN DATE_ADD(COALESCE(c.dod, c.t), {LABEL_LAG_DAYS}) END AS label_known_date,
       CASE WHEN l.y IS NOT NULL AND c.dod IS NULL THEN 1 ELSE 0 END             AS label_known_fallback
FROM c
LEFT JOIN cp            ON c.claim_id = cp.claim_id
LEFT JOIN pt            ON cp.term_id = pt.term_id
LEFT JOIN seller_size ss ON pt.agent_code = ss.agent_code
LEFT JOIN th            ON cp.term_id = th.term_id
LEFT JOIN {CAT}.fwa_g_label l ON c.claim_no = l.claim_no
"""
write_table(F01_SQL, "fwa_g_claim_ctx")

# COMMAND ----------

# FWA-G-F01-CHK | grain, coverage, house sellers, business_type values
# expect rows = claims = 432,140 ; labelled = 64,374 ; with_term = 431,936
display(spark.sql(f"""
SELECT COUNT(*) AS rows, COUNT(DISTINCT claim_id) AS claims,
       COUNT_IF(y IS NOT NULL) AS labelled, COUNT_IF(term_id IS NOT NULL) AS with_term,
       COUNT_IF(agent_code IS NOT NULL) AS with_agent, COUNT_IF(is_house_seller) AS claims_on_house_sellers,
       COUNT_IF(is_aggregator_hospital) AS claims_at_aggregators,
       COUNT_IF(h0 IS NOT NULL) AS with_h0, COUNT_IF(h1 IS NOT NULL) AS with_h1, COUNT_IF(h2 IS NOT NULL) AS with_h2,
       COUNT_IF(t IS NULL) AS no_intimation_date,
       COUNT_IF(days_from_term_start < 0) AS negative_term_days,
       COUNT_IF(label_known_fallback = 1) AS labels_using_fallback_date
FROM {CAT}.fwa_g_claim_ctx"""))
# house / channel seller codes found by the threshold (codes only, rule 6) -> report in the hand-back
display(spark.sql(f"""
SELECT agent_code, MAX(sub_channel) AS sub_channel, COUNT(DISTINCT term_id) AS claim_linked_terms, COUNT(*) AS claims
FROM {CAT}.fwa_g_claim_ctx WHERE is_house_seller GROUP BY agent_code ORDER BY claim_linked_terms DESC"""))
# business_type values: is_new_business = value starts with 'NEW' or contains 'FRESH'. If the real new-business
# value looks different, fix the CASE in F01 and re-run F01..F03.
display(spark.sql(f"""
SELECT business_type, is_new_business, COUNT(*) AS claims FROM {CAT}.fwa_g_claim_ctx GROUP BY 1, 2 ORDER BY claims DESC"""))

# COMMAND ----------

# FWA-G-F02 | as-of counts per (claim, entity): one window pass over claim events + label events
# A claim at entity e sees: claims at e on earlier days; labels at e known on earlier days.
F02_SQL = f"""
WITH x AS (SELECT * FROM {CAT}.fwa_g_claim_ctx WHERE t IS NOT NULL),
ce AS (
              SELECT claim_id, 'MEMBER' AS etype, member_code AS ekey FROM x WHERE member_code IS NOT NULL
    UNION ALL SELECT claim_id, 'POLICY_TERM', term_id      FROM x WHERE term_id IS NOT NULL
    UNION ALL SELECT claim_id, 'HOSPITAL',    hospital_code FROM x WHERE hospital_code IS NOT NULL
    UNION ALL SELECT claim_id, 'AGENT',       agent_code   FROM x WHERE agent_code IS NOT NULL AND NOT is_house_seller
    UNION ALL SELECT claim_id, 'AGENT_HOSPITAL', concat(agent_code, '|', hospital_code) FROM x
              WHERE agent_code IS NOT NULL AND hospital_code IS NOT NULL
                AND NOT is_house_seller AND NOT is_aggregator_hospital
    UNION ALL SELECT claim_id, 'HIER_L0', h0 FROM x WHERE h0 IS NOT NULL
    UNION ALL SELECT claim_id, 'HIER_L1', h1 FROM x WHERE h1 IS NOT NULL
    UNION ALL SELECT claim_id, 'HIER_L2', h2 FROM x WHERE h2 IS NOT NULL
    UNION ALL SELECT claim_id, 'BRANCH',  branch_code FROM x WHERE branch_code IS NOT NULL
),
ev AS (
    -- claim event: on the intimation day
    SELECT ce.etype, ce.ekey, ce.claim_id, DATEDIFF(x.t, DATE'1970-01-01') AS day,
           1 AS is_claim, 0 AS is_lab, x.early90, x.is_new_business, 0 AS y, 0 AS pre_k
    FROM ce JOIN x ON ce.claim_id = x.claim_id
    UNION ALL
    -- label event: on the label-known day (A25)
    SELECT ce.etype, ce.ekey, ce.claim_id, DATEDIFF(x.label_known_date, DATE'1970-01-01') AS day,
           0, 1, 0, 0, x.y, CASE WHEN x.t < DATE'{KNOW_CUT}' THEN 1 ELSE 0 END
    FROM ce JOIN x ON ce.claim_id = x.claim_id
    WHERE x.y IS NOT NULL AND x.label_known_date IS NOT NULL
),
w AS (
    SELECT etype, ekey, claim_id, day, is_claim,
           SUM(is_claim)                   OVER w_all AS n_prior,
           SUM(is_claim)                   OVER w_365 AS n_365,
           SUM(is_claim)                   OVER w_90  AS n_90,
           SUM(is_claim * early90)         OVER w_365 AS early90_365,
           SUM(is_claim * is_new_business) OVER w_365 AS nb_365,
           SUM(is_lab)                     OVER w_all AS lab_known,
           SUM(is_lab * y)                 OVER w_all AS pos_known,
           SUM(is_lab * pre_k)             OVER w_all AS lab_prek,
           SUM(is_lab * pre_k * y)         OVER w_all AS pos_prek,
           MAX(CASE WHEN is_claim = 1 THEN day END) OVER w_all AS last_claim_day
    FROM ev
    WINDOW w_all AS (PARTITION BY etype, ekey ORDER BY day RANGE BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING),
           w_365 AS (PARTITION BY etype, ekey ORDER BY day RANGE BETWEEN 365 PRECEDING AND 1 PRECEDING),
           w_90  AS (PARTITION BY etype, ekey ORDER BY day RANGE BETWEEN 90 PRECEDING AND 1 PRECEDING)
)
SELECT etype, ekey, claim_id,
       COALESCE(n_prior, 0)     AS n_prior,
       COALESCE(n_365, 0)       AS n_365,
       COALESCE(n_90, 0)        AS n_90,
       COALESCE(early90_365, 0) AS early90_365,
       COALESCE(nb_365, 0)      AS nb_365,
       COALESCE(lab_known, 0)   AS lab_known,
       COALESCE(pos_known, 0)   AS pos_known,
       COALESCE(lab_prek, 0)    AS lab_prek,
       COALESCE(pos_prek, 0)    AS pos_prek,
       day - last_claim_day     AS days_since_prev
FROM w
WHERE is_claim = 1
"""
write_table(F02_SQL, "fwa_g_entity_asof")

# COMMAND ----------

# FWA-G-F02-CHK | one row per (claim, entity type); coverage per entity type
display(spark.sql(f"""
SELECT etype, COUNT(*) AS rows, COUNT(DISTINCT claim_id) AS claims, COUNT(DISTINCT ekey) AS entities,
       ROUND(100 * AVG(CASE WHEN n_prior > 0 THEN 1 ELSE 0 END), 2)   AS pct_with_earlier_claims,
       ROUND(100 * AVG(CASE WHEN lab_known > 0 THEN 1 ELSE 0 END), 2) AS pct_with_known_labels,
       PERCENTILE_APPROX(n_365, 0.5) AS p50_n_365, MAX(n_365) AS max_n_365,
       COUNT_IF(pos_known > lab_known OR pos_prek > lab_prek OR lab_prek > lab_known) AS impossible_rows
FROM {CAT}.fwa_g_entity_asof GROUP BY etype ORDER BY etype"""))
# expect rows = claims for every etype; impossible_rows = 0

# COMMAND ----------

# FWA-G-F03 | feature table: one row per claim (pivot + ratios + pair lift + agent exposure + same stay)
pivot_cols = ",\n       ".join(
    f"MAX(CASE WHEN etype = '{e}' THEN {m} END) AS {p}_{m}" for e, p in ETYPES.items() for m in METRICS)

derived = []
for p in ETYPES.values():
    derived += [
        f"CASE WHEN {p}_n_365 >= {MIN_N} THEN try_divide({p}_early90_365, {p}_n_365) END AS {p}_early90_share",
        f"CASE WHEN {p}_n_365 >= {MIN_N} THEN try_divide({p}_nb_365, {p}_n_365) END AS {p}_nb_share",
        f"CASE WHEN {p}_lab_known > 0 THEN ({p}_pos_known + {SHRINK_M} * {SHRINK_P0}) / ({p}_lab_known + {SHRINK_M}) END AS {p}_rate_known",
        f"CASE WHEN {p}_lab_prek > 0 THEN ({p}_pos_prek + {SHRINK_M} * {SHRINK_P0}) / ({p}_lab_prek + {SHRINK_M}) END AS {p}_rate_prek",
    ]
derived_sql = ",\n       ".join(derived)

F03_SQL = f"""
WITH piv AS (
    SELECT claim_id,
       {pivot_cols}
    FROM {CAT}.fwa_g_entity_asof
    GROUP BY claim_id
),
x AS (SELECT claim_id, claim_no, t, agent_code, is_house_seller FROM {CAT}.fwa_g_claim_ctx),
daily AS (SELECT DATEDIFF(t, DATE'1970-01-01') AS day, COUNT(*) AS n FROM x WHERE t IS NOT NULL GROUP BY 1),
glob AS (   -- all scoped claims intimated in the 365 days before (global market size for pair lift)
    SELECT day, COALESCE(SUM(n) OVER (ORDER BY day RANGE BETWEEN 365 PRECEDING AND 1 PRECEDING), 0) AS glob_n_365
    FROM daily
),
exm AS (    -- policies issued per seller per month (all issuance rows from 2022)
    SELECT CAST(seller_code AS STRING) AS seller_code, YEAR(m) * 12 + MONTH(m) AS mi, SUM(n) AS n
    FROM (SELECT seller_code, TRY_CAST(issue_month AS DATE) AS m, n_policy_terms_issued AS n
          FROM {CAT}.fwa_g_seller_exposure)
    WHERE m IS NOT NULL
    GROUP BY 1, 2
),
agt_pol AS (  -- policies the claim's agent issued in the 12 full months before the claim's month
    SELECT x.claim_id, SUM(e.n) AS agt_pol_12m
    FROM x JOIN exm e
      ON e.seller_code = x.agent_code
     AND e.mi BETWEEN YEAR(x.t) * 12 + MONTH(x.t) - 12 AND YEAR(x.t) * 12 + MONTH(x.t) - 1
    WHERE NOT x.is_house_seller
    GROUP BY x.claim_id
),
ss AS (SELECT DISTINCT src AS claim_id FROM {CAT}.fwa_g_edge_claim_same_stay),
base AS (
    SELECT x.claim_id, x.claim_no, piv.*  EXCEPT (claim_id),
           g.glob_n_365, a.agt_pol_12m,
           CASE WHEN ss.claim_id IS NOT NULL THEN 1 ELSE 0 END AS same_stay_prior
    FROM x
    LEFT JOIN piv     ON x.claim_id = piv.claim_id
    LEFT JOIN glob g  ON DATEDIFF(x.t, DATE'1970-01-01') = g.day
    LEFT JOIN agt_pol a ON x.claim_id = a.claim_id
    LEFT JOIN ss      ON x.claim_id = ss.claim_id
)
SELECT *,
       {derived_sql},
       CASE WHEN agt_n_365 >= {MIN_N} THEN try_divide(pair_n_365, agt_n_365) END AS pair_share,
       CASE WHEN agt_n_365 >= {MIN_N} AND hosp_n_365 >= {MIN_N}
            THEN try_divide(pair_n_365 * glob_n_365, agt_n_365 * hosp_n_365) END AS pair_lift,
       CASE WHEN hosp_n_365 >= 20 THEN try_divide(4.0 * hosp_n_90, hosp_n_365) END AS hosp_growth,
       CASE WHEN agt_pol_12m >= 10 THEN try_divide(100.0 * agt_n_365, agt_pol_12m) END AS agt_claims_per_100_pol
FROM base
"""
write_table(F03_SQL, "fwa_g_feat_graph_v0")

# COMMAND ----------

# FWA-G-F03-CHK | grain + fill of the main features (all claims and labelled claims)
display(spark.sql(f"""
SELECT COUNT(*) AS rows, COUNT(DISTINCT f.claim_id) AS claims,
       ROUND(100 * AVG(CASE WHEN hosp_n_prior > 0 THEN 1 ELSE 0 END), 2) AS pct_hosp_history,
       ROUND(100 * AVG(CASE WHEN agt_n_prior  > 0 THEN 1 ELSE 0 END), 2) AS pct_agent_history,
       ROUND(100 * AVG(CASE WHEN mem_n_prior  > 0 THEN 1 ELSE 0 END), 2) AS pct_member_history,
       ROUND(100 * AVG(CASE WHEN pair_lift IS NOT NULL THEN 1 ELSE 0 END), 2) AS pct_pair_lift,
       ROUND(100 * AVG(CASE WHEN agt_claims_per_100_pol IS NOT NULL THEN 1 ELSE 0 END), 2) AS pct_agent_intensity,
       SUM(same_stay_prior) AS same_stay_claims,
       ROUND(100 * AVG(CASE WHEN x.y IS NOT NULL THEN CASE WHEN hosp_lab_known > 0 THEN 1 ELSE 0 END END), 2)
                                                                          AS pct_labelled_with_hosp_labels
FROM {CAT}.fwa_g_feat_graph_v0 f JOIN {CAT}.fwa_g_claim_ctx x ON f.claim_id = x.claim_id"""))
# expect rows = claims = 432,140 ; same_stay_claims = 11,412

# COMMAND ----------

# FWA-G-F04 | brute-force cross-check of the window logic on 500 random claims (HOSPITAL relation)
# Recounts earlier claims (365 d) and known labels with a plain self-join; must match fwa_g_entity_asof exactly.
display(spark.sql(f"""
WITH s AS (SELECT claim_id, hospital_code, t FROM {CAT}.fwa_g_claim_ctx
           WHERE hospital_code IS NOT NULL AND t IS NOT NULL ORDER BY rand(42) LIMIT 500),
bf AS (
    SELECT s.claim_id,
           COUNT_IF(o.t < s.t AND o.t >= DATE_SUB(s.t, 365))                         AS bf_n_365,
           COUNT_IF(o.y IS NOT NULL AND o.label_known_date < s.t)                     AS bf_lab_known,
           COUNT_IF(o.y = 1 AND o.label_known_date < s.t)                             AS bf_pos_known
    FROM s JOIN {CAT}.fwa_g_claim_ctx o ON o.hospital_code = s.hospital_code AND o.t IS NOT NULL
    GROUP BY s.claim_id
)
SELECT COUNT(*) AS sampled,
       COUNT_IF(bf.bf_n_365     <> a.n_365)     AS mismatch_n_365,
       COUNT_IF(bf.bf_lab_known <> a.lab_known) AS mismatch_lab_known,
       COUNT_IF(bf.bf_pos_known <> a.pos_known) AS mismatch_pos_known
FROM bf JOIN {CAT}.fwa_g_entity_asof a ON a.claim_id = bf.claim_id AND a.etype = 'HOSPITAL'"""))
# expect all mismatch_* = 0 (if not, stop and report: the window logic is wrong)
