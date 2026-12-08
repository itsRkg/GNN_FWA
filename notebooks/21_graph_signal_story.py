# Databricks notebook source
# MAGIC %md
# MAGIC # 21 · Does the graph carry FWA signal? — cells FWA-G-S00 … S10
# MAGIC
# MAGIC Run **after** notebook 20 (needs `fwa_g_claim_ctx`, `fwa_g_feat_graph_v0`). Pure analysis: reads tables, writes
# MAGIC only `fwa_g_story_*` result tables and an output folder (HTML report + PNG charts + `story_numbers.json`).
# MAGIC
# MAGIC | Cell | Question it answers | Graph idea behind it |
# MAGIC |---|---|---|
# MAGIC | S03 | How many claims have neighbours with history at all? | coverage / cold start |
# MAGIC | S04 | **Memory test:** does what we knew by Feb 2024 about a claim's neighbours predict 2025–26 discrepancies (other label source, 12-month gap)? | label homophily per relation, by hop distance |
# MAGIC | S05 | Is discrepancy concentrated in entities beyond chance? Are there managers whose team is hot while no single seller stands out? | clustering vs random relabelling; hierarchy roll-up |
# MAGIC | S06 | Do label-free structure patterns (early-claim books, agent→hospital funnelling, repeat stays) predict discrepancy? | structure-only signal (no investigator bias) |
# MAGIC | S07 | Do agent–hospital rings found in 2022–Feb 2024 stay hot in 2025–26? | communities (Louvain) |
# MAGIC | S08 | Does the graph improve a model? | quick XGBoost ablation, SHAP by relation, within-hospital AUC |
# MAGIC | S09 | Go / no-go for the GNN | pre-set gates |
# MAGIC
# MAGIC **Fixed rules:** every comparison uses **O/E** = observed discrepant ÷ expected, where expected = the positive share
# MAGIC of the claim's **intimation month** (labels change source and level over time). Label-known date = dod + 10 days
# MAGIC (**assumption A25**). Labels exist only for reviewed claims. Codes are shown, person names never.

# COMMAND ----------

# FWA-G-S00 | parameters, imports, helpers
import os, json, base64, io, math, datetime as dt
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CAT = "abhi_bi_platform_prod.ga"
KNOW_CUT = "2024-03-01"          # memory test: knowledge = labels of claims intimated before this date (same as nb 20)
TEST_START = "2025-03-01"        # test pool for S03-S07 = labelled claims intimated from this date (PMS_V4 period)
TRAIN_START, VAL_START, MODEL_TEST_START = "2025-03-01", "2025-11-01", "2026-01-01"   # S08 quick ablation split
ALERT_SHARES = [0.2, 0.3, 0.4]   # share of test claims flagged when reporting recall / precision
N_PERM = 200                     # random relabellings for S05
MIN_GROUP_N = 100                # a group / bin is shown only with at least this many claims
K_SHRINK = 5.0                   # [CHOICE] entity record = (O + 5) / (E + 5): earlier O/E shrunk toward 1
HOT_OE, HOT_MIN_N = 1.5, 20      # [CHOICE] "hot" entity = >= 20 labelled claims and O/E >= 1.5 (S05)
BOSS_OE = 1.2                    # [CHOICE] hidden-manager pattern: team O/E >= 1.2 (S05)
RUN_RINGS = True                 # S07 (Louvain). Set False if networkx is missing or the cell is slow
RING_MIN_CLAIMS, RING_MIN_SHARE, RING_MIN_LIFT = 3, 0.20, 3.0   # [CHOICE] "strong tie" agent -> hospital
SEED = 42
LABEL_LAG_DAYS = 10              # only used in captions (A25); the features were built in notebook 20
OUT_DIR = os.path.join(os.getcwd(), "fwa_g_story_out")

# Gates for S09 [CHOICE, fixed before looking at results]
GATE_MEMORY_OE, GATE_MEMORY_LO, GATE_MEMORY_N = 1.30, 1.10, 300
GATE_STRUCT_OE, GATE_STRUCT_LO, GATE_STRUCT_AUC, GATE_STRUCT_K = 1.30, 1.10, 0.55, 2
GATE_MODEL_PRAUC_GAIN, GATE_MODEL_WITHIN_HOSP_AUC = 0.02, 0.60

try:
    os.makedirs(OUT_DIR, exist_ok=True)
    open(os.path.join(OUT_DIR, ".write_test"), "w").write("ok")
except Exception as e:  # workspace folder not writable -> local disk; copy out with dbutils.fs.cp (see brief)
    print("cannot write to", OUT_DIR, "->", e)
    OUT_DIR = "/tmp/fwa_g_story_out"
    os.makedirs(OUT_DIR, exist_ok=True)
print("outputs go to", OUT_DIR)

# relations: column prefix (notebook 20), display name, hops from the claim to the entity
REL = [("mem", "Member", 1), ("term", "Policy term", 1), ("hosp", "Hospital", 1),
       ("agt", "Agent (seller)", 2), ("pair", "Agent × hospital pair", 2), ("br", "Branch", 2),
       ("h0", "Front-line seller (FLS)", 2), ("h1", "First manager above FLS", 3), ("h2", "Second manager above", 4)]
REL_NAME = {p: n for p, n, _ in REL}
REL_KEY = {"mem": "member_code", "term": "term_id", "hosp": "hospital_code", "agt": "agent_key", "pair": "pair_key",
           "br": "branch_code", "h0": "h0", "h1": "h1", "h2": "h2"}

# chart style (reference palette, light mode): text inks for text, blue / orange for the two series, gray = neutral
BLUE, ORANGE, GRAY, INK, INK2 = "#257de0", "#f47230", "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "font.size": 10, "axes.edgecolor": "#cccccc",
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#ececec", "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "legend.frameon": False, "axes.titlesize": 11, "axes.titleweight": "bold"})

FIGS, TABLES, NUM = [], {}, {}      # collected for the HTML report and the hand-back


def save_fig(fig, key, title, caption):
    path = os.path.join(OUT_DIR, f"{key}.png")
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    buf = io.BytesIO(); fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white")
    FIGS.append(dict(key=key, title=title, caption=caption, b64=base64.b64encode(buf.getvalue()).decode()))
    plt.close(fig)


def keep_table(key, title, frame, caption=""):
    TABLES[key] = dict(title=title, df=frame.copy(), caption=caption)
    try:
        sdf = spark.createDataFrame(frame.astype({c: "string" for c in frame.columns if frame[c].dtype == object}))
        sdf.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{CAT}.fwa_g_story_{key}")
    except Exception as e:
        print("note: could not save table", key, "->", str(e)[:200])
    display(frame)


def auc_np(y, s):
    """ROC-AUC via ranks (no sklearn needed). NaN scores dropped."""
    y = np.asarray(y, float); s = np.asarray(s, float); ok = ~np.isnan(s); y, s = y[ok], s[ok]
    n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    r = pd.Series(s).rank().to_numpy()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def ap_np(y, s):
    """Average precision (PR-AUC)."""
    y = np.asarray(y, float); s = np.asarray(s, float)
    o = np.argsort(-s, kind="mergesort"); y = y[o]
    tp = np.cumsum(y); prec = tp / np.arange(1, len(y) + 1)
    return float((prec * y).sum() / max(y.sum(), 1))


def within_auc(y, s, g, min_n=30):
    """Claim-weighted mean AUC inside groups (e.g. months, hospitals) that have both classes."""
    d = pd.DataFrame({"y": np.asarray(y), "s": np.asarray(s, float), "g": np.asarray(g)}).dropna()
    num = den = 0.0
    for _, x in d.groupby("g"):
        if len(x) >= min_n and 0 < x.y.sum() < len(x):
            num += auc_np(x.y, x.s) * len(x); den += len(x)
    return (num / den if den else np.nan), int(den)


def oe_row(d):
    n = len(d); O = float(d["y"].sum()); E = float(d["p_month"].sum())
    r = O / E if E > 0 else np.nan
    lo, hi = ((r * math.exp(-1.96 / math.sqrt(O)), r * math.exp(1.96 / math.sqrt(O))) if O > 0 else (np.nan, np.nan))
    return dict(claims=n, discrepant=int(O), pos_rate=round(O / n, 3) if n else np.nan,
                expected=round(E, 1), oe=round(r, 2), oe_lo=round(lo, 2), oe_hi=round(hi, 2))


def md_table(frame, max_rows=40):
    """Small markdown table (no tabulate dependency) for the hand-back."""
    f = frame.head(max_rows).copy()
    cols = [str(c) for c in f.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in f.itertuples(index=False):
        lines.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in r) + " |")
    return "\n".join(lines)

print("helpers ready")

# COMMAND ----------

# FWA-G-S01 | the graph at a glance (row counts of the node and edge tables)
GLANCE = [("Claims (nodes)", "fwa_g_node_claim"), ("Members", "fwa_g_node_member"),
          ("Policy terms", "fwa_g_node_policy_term"), ("Hospitals", "fwa_g_node_hospital"),
          ("Agents", "fwa_g_node_salesperson"), ("Managers + FLS", "fwa_g_node_manager"),
          ("Branches", "fwa_g_node_branch"),
          ("Claim → member edges", "fwa_g_edge_claim_member"), ("Claim → policy edges", "fwa_g_edge_claim_policy"),
          ("Claim → hospital edges", "fwa_g_edge_claim_hospital"), ("Member → policy edges", "fwa_g_edge_member_policy"),
          ("Policy → agent edges", "fwa_g_edge_policy_seller"), ("Hierarchy edges", "fwa_g_edge_hierarchy"),
          ("Policy → branch edges", "fwa_g_edge_policy_branch"), ("Same-stay edges", "fwa_g_edge_claim_same_stay"),
          ("Labelled claims", "fwa_g_label")]
rows = []
for name, t in GLANCE:
    try:
        rows.append(dict(item=name, table=t, rows=spark.table(f"{CAT}.{t}").count()))
    except Exception as e:
        rows.append(dict(item=name, table=t, rows=None))
glance = pd.DataFrame(rows)
NUM["graph_rows"] = {r["item"]: r["rows"] for r in rows}
keep_table("glance", "The graph at a glance", glance)

# COMMAND ----------

# FWA-G-S02 | analysis frame: every labelled claim + claim-row (L0) attributes + graph features
LAB_SQL = f"""
SELECT x.claim_id, x.claim_no, x.t, x.t_month, x.y, x.selected_label_source,
       x.member_code, x.term_id, x.hospital_code, x.agent_code, x.branch_code, x.h0, x.h1, x.h2, x.sheet,
       x.is_house_seller, x.is_aggregator_hospital,
       CAST(x.days_from_term_start AS DOUBLE)                         AS days_from_term_start,
       CAST(x.planned AS DOUBLE)                                      AS planned,
       CAST(DATEDIFF(x.expected_dod, x.expected_doa) AS DOUBLE)       AS expected_stay_days,
       TRY_CAST(c.age_candidate AS DOUBLE)                            AS age_candidate,
       CAST(c.claim_category AS STRING)                               AS claim_category,
       CAST(c.network_status_raw AS STRING)                           AS network_status,
       CAST(c.admission_type AS STRING)                               AS admission_type,
       CAST(c.icd_level1 AS STRING)                                   AS icd_level1,
       CAST(p.product_code AS STRING)                                 AS product_code,
       CAST(p.business_type AS STRING)                                AS business_type,
       TRY_CAST(p.sum_insured AS DOUBLE)                              AS sum_insured,
       CAST(p.pricing_zone AS STRING)                                 AS pricing_zone,
       CAST(p.policy_term AS STRING)                                  AS policy_term,
       TRY_CAST(p.policy_num_renewal_years AS DOUBLE)                 AS renewal_years,
       CAST(p.stp_nstp AS STRING)                                     AS stp_nstp,
       TRY_CAST(p.number_of_members AS DOUBLE)                        AS number_of_members,
       CAST(p.family_type AS STRING)                                  AS family_type,
       CAST(m.gender AS STRING)                                       AS gender,
       CAST(mp.relationship_with_proposer AS STRING)                  AS relationship,
       CAST(mp.is_proposer AS STRING)                                 AS is_proposer,
       f.* EXCEPT (claim_id, claim_no)
FROM {CAT}.fwa_g_claim_ctx x
JOIN {CAT}.fwa_g_node_claim c              ON c.id = x.claim_id
LEFT JOIN {CAT}.fwa_g_node_policy_term p   ON p.id = x.term_id
LEFT JOIN {CAT}.fwa_g_node_member m        ON m.id = concat('Member:', x.member_code)
LEFT JOIN {CAT}.fwa_g_edge_member_policy mp ON mp.src = concat('Member:', x.member_code) AND mp.dst = x.term_id
LEFT JOIN {CAT}.fwa_g_feat_graph_v0 f      ON f.claim_id = x.claim_id
WHERE x.y IS NOT NULL AND x.t IS NOT NULL
"""
df = spark.sql(LAB_SQL).toPandas()
n_raw = len(df)
df = df.drop_duplicates("claim_id")
print(f"labelled claims: {len(df):,} (rows before de-dup {n_raw:,}; expect 64,374)")
df["t"] = pd.to_datetime(df["t"])
df["y"] = df["y"].astype(int)
from decimal import Decimal
for c in df.columns:   # Spark DECIMAL arrives as Python Decimal objects -> float
    if df[c].dtype == object:
        nn = df[c].dropna()
        if len(nn) and isinstance(nn.iloc[0], Decimal):
            df[c] = pd.to_numeric(df[c], errors="coerce").astype(float)
df["agent_key"] = np.where(df.is_house_seller.fillna(False).astype(bool), None, df.agent_code)
df["pair_key"] = np.where(df.agent_key.notna() & df.hospital_code.notna() & ~df.is_aggregator_hospital.fillna(False).astype(bool),
                          df.agent_code.astype(str) + "|" + df.hospital_code.astype(str), None)
df["p_month"] = df.groupby("t_month")["y"].transform("mean")      # expected rate for O/E
T = df[df.t >= pd.Timestamp(TEST_START)].copy()
NUM["labelled_claims"] = int(len(df)); NUM["test_pool_claims"] = int(len(T))
NUM["test_pool_pos_rate"] = round(float(T.y.mean()), 3) if len(T) else None
print(f"test pool (intimated from {TEST_START}): {len(T):,} claims, positive share {T.y.mean():.3f}")
display(df.groupby(["selected_label_source"]).agg(claims=("y", "size"), pos_rate=("y", "mean")).reset_index())

# COMMAND ----------

# FWA-G-S03 | coverage: share of test-pool claims whose neighbour in each relation has history
rows = []
for p, name, hops in REL:
    has = T[f"{p}_n_prior"].notna()
    rows.append(dict(relation=name, hops=hops,
                     pct_with_this_link=round(100 * has.mean(), 1),
                     pct_earlier_claims=round(100 * (T[f"{p}_n_prior"].fillna(0) > 0).mean(), 1),
                     pct_known_labels_rolling=round(100 * (T[f"{p}_lab_known"].fillna(0) > 0).mean(), 1),
                     pct_labels_before_cut=round(100 * (T[f"{p}_lab_prek"].fillna(0) > 0).mean(), 1)))
cov = pd.DataFrame(rows)
any_hist = np.zeros(len(T), bool)
for p, _, _ in REL:
    any_hist |= (T[f"{p}_lab_prek"].fillna(0) > 0).to_numpy()
NUM["pct_test_claims_any_prek_history"] = round(100 * any_hist.mean(), 1)
keep_table("coverage", "Coverage: how many 2025–26 claims have neighbours with history", cov,
           f"{NUM['pct_test_claims_any_prek_history']}% of test claims have at least one neighbour with a label from before {KNOW_CUT}.")

# COMMAND ----------

# FWA-G-S04 | MEMORY TEST (hero) + rolling A25 version
# memory : each entity's record = discrepant vs expected among its labelled claims intimated before KNOW_CUT
#          (Feb 2024 knowledge, GDNA / fraud-list labels), scored on 2025-26 claims (PMS labels, 12-month gap)
# rolling: entity's earlier discrepancy rate from labels known by the claim's intimation (A25), notebook 20
# Test claims are split into thirds by their neighbour's record; O/E per third.
PRE = df[df.t < pd.Timestamp(KNOW_CUT)]
GRP = [("none", "no earlier record"), ("low", "bottom third"), ("mid", "middle third"), ("top", "top third")]


def thirds(score):
    g = pd.Series("no earlier record", index=score.index, dtype=object)
    ok = score.notna()
    if ok.sum() >= 30:
        g[ok] = pd.qcut(score[ok].rank(method="first"), 3, labels=["bottom third", "middle third", "top third"]).astype(str)
    return g


rows, RISK = [], {}
for mode in ["memory", "rolling"]:
    for p, name, hops in REL:
        key = REL_KEY[p]
        d = T[T[key].notna()]
        if mode == "memory":
            rec = PRE[PRE[key].notna()].groupby(key).agg(O=("y", "sum"), E=("p_month", "sum"))
            risk = d[key].map((rec.O + K_SHRINK) / (rec.E + K_SHRINK))
        else:
            risk = d[f"{p}_rate_known"]
        RISK[(mode, p)] = risk
        grp = thirds(risk)
        row = dict(mode=mode, relation=name, hops=hops)
        for g, lab in GRP:
            r = oe_row(d[grp == lab])
            row.update({f"{g}_claims": r["claims"], f"{g}_oe": r["oe"], f"{g}_lo": r["oe_lo"], f"{g}_hi": r["oe_hi"]})
        ok = risk.notna()
        row["auc_within_month"] = round(within_auc(d.y[ok], risk[ok], d.t_month[ok])[0], 3) if ok.sum() else np.nan
        row["top_vs_bottom"] = round(row["top_oe"] / row["low_oe"], 2) if row["low_oe"] and row["low_oe"] > 0 else np.nan
        rows.append(row)
mem = pd.DataFrame(rows)
keep_table("memory_test", "Memory test: discrepancy O/E of 2025–26 claims, by their neighbour's earlier record", mem,
           f"Neighbour record = its labelled claims before {KNOW_CUT}: (discrepant + {K_SHRINK:g}) / (expected + {K_SHRINK:g}). "
           "Claims split into thirds by that record. O/E = observed ÷ expected for the intimation month.")

# hero chart: two panels (memory | rolling), bottom third vs top third, relations ordered by hop distance
LIGHT, DARK = "#84b9f3", "#0f4a96"    # ordinal blues (low -> high record)
fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
order = [n for _, n, _ in REL][::-1]
for ax, mode in zip(axes, ["memory", "rolling"]):
    m = mem[mem["mode"] == mode].set_index("relation").reindex(order)
    yy = np.arange(len(order))
    for i, rel in enumerate(order):
        if (m.loc[rel, "low_claims"] >= MIN_GROUP_N) and (m.loc[rel, "top_claims"] >= MIN_GROUP_N):
            ax.plot([m.loc[rel, "low_oe"], m.loc[rel, "top_oe"]], [i, i], color="#d9d9d9", lw=2, zorder=1)
    for g, col, lab in [("low", LIGHT, "neighbour in bottom third by earlier record"),
                        ("top", DARK, "neighbour in top third by earlier record")]:
        ok = (m[f"{g}_claims"] >= MIN_GROUP_N).to_numpy()
        x, lo, hi = m[f"{g}_oe"].to_numpy(float), m[f"{g}_lo"].to_numpy(float), m[f"{g}_hi"].to_numpy(float)
        ax.errorbar(x[ok], yy[ok], xerr=[x[ok] - lo[ok], hi[ok] - x[ok]], fmt="o", ms=8, color=col,
                    ecolor=col, elinewidth=1.5, capsize=0, label=lab, mec="white", mew=1.5, zorder=3)
    for i, rel in enumerate(order):
        if m.loc[rel, "top_claims"] >= MIN_GROUP_N and not np.isnan(m.loc[rel, "top_oe"]):
            ax.text(m.loc[rel, "top_oe"], i + 0.28, f"{m.loc[rel, 'top_oe']:.2f}", ha="center", fontsize=8, color=INK)
    ax.axvline(1, color=GRAY, lw=1, ls="--", zorder=0)
    ax.set_yticks(yy); ax.set_yticklabels(order)
    ax.set_xlabel("discrepancy O/E (1 = month average)")
    ax.set_title(f"Memory test: knowledge frozen before {KNOW_CUT}" if mode == "memory" else "Rolling: labels known by intimation (A25)")
axes[0].legend(loc="upper center", bbox_to_anchor=(1.05, 1.22), ncol=2)
save_fig(fig, "s04_memory_test", "Does a claim's neighbourhood remember earlier discrepancies?",
         f"Test pool: {len(T):,} labelled claims intimated from {TEST_START}. Points hidden when a group has < {MIN_GROUP_N} claims. "
         "Relations ordered by hop distance from the claim (top = nearest). Bars = 95% interval.")

best = mem[(mem["mode"] == "memory") & (mem.top_claims >= GATE_MEMORY_N)].sort_values("top_oe", ascending=False)
NUM["memory_best"] = best.head(3)[["relation", "top_claims", "top_oe", "top_lo", "low_oe", "top_vs_bottom", "auc_within_month"]].to_dict("records")

# COMMAND ----------

# FWA-G-S05 | CONCENTRATION beyond chance (random relabelling within month) + hidden-manager pattern
rng = np.random.default_rng(SEED)
y_all = df["y"].to_numpy().astype(float)
p_all = df["p_month"].to_numpy()
month_groups = [np.flatnonzero(df["t_month"].to_numpy() == m) for m in df["t_month"].unique()]
PERMS = np.empty((N_PERM, len(df)), dtype=np.int8)
for k in range(N_PERM):
    yp = y_all.copy()
    for idx in month_groups:
        yp[idx] = rng.permutation(yp[idx])
    PERMS[k] = yp


def hot_count(idx, yv, E, n, min_n=HOT_MIN_N, oe_min=HOT_OE):
    O = np.bincount(idx, weights=yv, minlength=len(E))
    keep = n >= min_n
    return int(((O[keep] / np.maximum(E[keep], 1e-9)) >= oe_min).sum()), O


rows = []
for p, name, hops in REL:
    key = REL_KEY[p]
    mask = df[key].notna().to_numpy()
    idx, uniq = pd.factorize(df.loc[mask, key])
    n = np.bincount(idx).astype(float); E = np.bincount(idx, weights=p_all[mask]); V = np.bincount(idx, weights=p_all[mask] * (1 - p_all[mask]))
    keep = n >= HOT_MIN_N
    def chi(yv):
        O = np.bincount(idx, weights=yv, minlength=len(E))
        return float((((O - E) ** 2) / np.maximum(V, 1e-9))[keep].sum())
    obs_chi = chi(y_all[mask]); null_chi = np.array([chi(PERMS[k][mask]) for k in range(N_PERM)])
    obs_hot, _ = hot_count(idx, y_all[mask], E, n)
    null_hot = np.array([hot_count(idx, PERMS[k][mask].astype(float), E, n)[0] for k in range(N_PERM)])
    rows.append(dict(relation=name, hops=hops, entities_with_min_labelled=int(keep.sum()),
                     hot_entities_observed=obs_hot, hot_entities_by_chance=round(null_hot.mean(), 1),
                     hot_by_chance_p95=int(np.percentile(null_hot, 95)),
                     clustering_index=round(obs_chi / max(null_chi.mean(), 1e-9), 2),
                     p_value=round(float((1 + (null_chi >= obs_chi).sum()) / (1 + N_PERM)), 3)))
conc = pd.DataFrame(rows)
keep_table("concentration", f"Concentration: entities with ≥{HOT_OE}× expected discrepancy, observed vs random relabelling", conc,
           f"Hot entity = ≥{HOT_MIN_N} labelled claims and O/E ≥ {HOT_OE}. Chance = labels shuffled {N_PERM}× within each month. "
           "Clustering index = observed spread ÷ spread under chance (1 = no clustering).")

fig, ax = plt.subplots(figsize=(9, 4.2))
c2 = conc[conc.entities_with_min_labelled > 0]
yy = np.arange(len(c2))[::-1]
ax.barh(yy + 0.2, c2.hot_entities_observed, height=0.36, color=BLUE, label="observed")
ax.barh(yy - 0.2, c2.hot_entities_by_chance, height=0.36, color=GRAY, label="expected by chance")
for yv, o, ch in zip(yy, c2.hot_entities_observed, c2.hot_entities_by_chance):
    ax.text(o, yv + 0.2, f" {o}", va="center", fontsize=9, color=INK)
    ax.text(ch, yv - 0.2, f" {ch:g}", va="center", fontsize=9, color=INK2)
ax.set_yticks(yy); ax.set_yticklabels(c2.relation); ax.set_xlabel(f"number of entities with ≥{HOT_OE}× expected discrepancy")
ax.legend(loc="lower right")
save_fig(fig, "s05_concentration", "Discrepancy is concentrated beyond chance",
         f"All {len(df):,} labelled claims. Entities need ≥{HOT_MIN_N} labelled claims. Chance = within-month random relabelling.")
NUM["concentration"] = conc[["relation", "hot_entities_observed", "hot_entities_by_chance", "clustering_index", "p_value"]].to_dict("records")

# hidden-manager pattern on h1 (first manager above the front line):
# hot team overall (≥10 discrepant, O/E ≥ BOSS_OE, ≥3 sellers) while the busiest seller carries ≤ 1/3 of it
d1 = df[df.h1.notna()].reset_index(drop=True)
m1 = df.h1.notna().to_numpy()
h1_idx, h1_keys = pd.factorize(d1.h1)
pair_idx, pair_keys = pd.factorize(d1.h1 + "||" + d1.h0.fillna("NA"))
pair_h1 = np.zeros(len(pair_keys), int); pair_h1[pair_idx] = h1_idx
E1 = np.bincount(h1_idx, weights=d1.p_month.to_numpy())
nsub = np.bincount(pair_h1, minlength=len(h1_keys))


def boss_flags(yv):
    O1 = np.bincount(h1_idx, weights=yv, minlength=len(h1_keys))
    Op = np.bincount(pair_idx, weights=yv, minlength=len(pair_keys))
    mx = np.zeros(len(h1_keys)); np.maximum.at(mx, pair_h1, Op)
    share = np.divide(mx, O1, out=np.ones_like(O1), where=O1 > 0)
    return (O1 >= 10) & (O1 / np.maximum(E1, 1e-9) >= BOSS_OE) & (share <= 1 / 3) & (nsub >= 3), O1, mx, share


flag, O1, mx, share = boss_flags(d1.y.to_numpy().astype(float))
null_boss = np.array([boss_flags(PERMS[k][m1].astype(float))[0].sum() for k in range(N_PERM)])
boss = pd.DataFrame({"manager": h1_keys, "sellers_below": nsub, "labelled": np.bincount(h1_idx),
                     "discrepant": O1.astype(int), "expected": E1.round(1), "oe": (O1 / np.maximum(E1, 1e-9)).round(2),
                     "max_by_one_seller": mx.astype(int), "top_seller_share": share.round(2)})[flag]
boss["sheet"] = boss.manager.map(d1.groupby("h1").sheet.first())
boss = boss.sort_values("oe", ascending=False)
NUM["hidden_managers"] = dict(observed=int(flag.sum()), chance_mean=round(float(null_boss.mean()), 1),
                              chance_p95=int(np.percentile(null_boss, 95)),
                              p_value=round(float((1 + (null_boss >= flag.sum()).sum()) / (1 + N_PERM)), 3))
print("hidden-manager pattern:", NUM["hidden_managers"])
keep_table("hidden_managers", "Managers whose team is hot while no single seller stands out", boss,
           f"Observed {int(flag.sum())} vs {null_boss.mean():.1f} expected by chance (95th pct {int(np.percentile(null_boss, 95))}). "
           "Hierarchy is the current mapping, not at issuance (B07).")

# COMMAND ----------

# FWA-G-S06 | STRUCTURE-ONLY signals (no labels used): O/E by bins, within-month AUC
STRUCT = [("agt_early90_share", "Agent: share of recent claims within 90 days of policy start"),
          ("agt_claims_per_100_pol", "Agent: claims per 100 policies sold (12 m)"),
          ("pair_lift", "Agent → hospital funnelling (× expected)"),
          ("pair_share", "Share of the agent's claims going to this hospital"),
          ("hosp_early90_share", "Hospital: share of claims within 90 days of policy start"),
          ("hosp_nb_share", "Hospital: share of claims from new-business policies"),
          ("hosp_growth", "Hospital: claim volume growth (90 d vs year)"),
          ("mem_n_prior", "Member: earlier claims"),
          ("mem_days_since_prev", "Member: days since previous claim"),
          ("term_n_prior", "Policy term: earlier claims on the same term"),
          ("same_stay_prior", "Earlier claim for the same stay (member + hospital + admission date)"),
          ("h0_early90_share", "Front-line seller: early-claim share"),
          ("h1_early90_share", "First manager: early-claim share"),
          ("br_early90_share", "Branch: early-claim share")]
NAN_GROUP = {"mem_days_since_prev": "no earlier claim"}
COUNT_CAP = {"mem_n_prior": 3, "term_n_prior": 2, "same_stay_prior": 1}
srows, brows = [], []
for col, label in STRUCT:
    if col not in T.columns:
        continue
    d = T if col in NAN_GROUP else T[T[col].notna()]
    if d[col].notna().sum() < MIN_GROUP_N:
        continue
    s = d[col]
    if col in COUNT_CAP:
        cap = COUNT_CAP[col]
        v = s.fillna(0).clip(upper=cap).astype(int)
        names = {i: (f"{i}+" if (i == cap and cap > 1) else str(i)) for i in range(cap + 1)}
        b = v.map(names); order_ = [names[i] for i in sorted(v.unique())]
    else:
        q = pd.qcut(s, 5, duplicates="drop")
        order_ = [str(c) for c in q.cat.categories]; b = q.astype(str)
        if col in NAN_GROUP:
            b = b.where(s.notna(), NAN_GROUP[col])
    ok = s.notna()
    auc, _ = within_auc(d.y[ok], s[ok], d.t_month[ok])
    higher = (auc >= 0.5) if not np.isnan(auc) else True
    bins = []
    for bv, g in d.groupby(b):
        r = oe_row(g); r.update(feature=col, bin=bv); bins.append(r)
    bins = pd.DataFrame(bins)
    bins["_o"] = bins["bin"].map({k_: i for i, k_ in enumerate(order_)}).fillna(-1)
    brows.append(bins.sort_values("_o").drop(columns="_o"))
    end_bin = order_[-1] if higher else order_[0]
    e = bins.set_index("bin").loc[end_bin]
    srows.append(dict(feature=col, signal=label, coverage_pct=round(100 * ok.sum() / len(T), 1),
                      auc_within_month=round(max(auc, 1 - auc), 3) if not np.isnan(auc) else np.nan,
                      risk_direction="higher = riskier" if higher else "lower = riskier",
                      riskiest_bin=end_bin, riskiest_bin_claims=int(e["claims"]),
                      riskiest_bin_oe=e["oe"], riskiest_bin_lo=e["oe_lo"], riskiest_bin_hi=e["oe_hi"]))
struct = pd.DataFrame(srows).sort_values("riskiest_bin_oe", ascending=False)
struct_bins = pd.concat(brows, ignore_index=True)[["feature", "bin", "claims", "discrepant", "pos_rate", "expected", "oe", "oe_lo", "oe_hi"]]
keep_table("structure_signals", "Structure-only signals (no labels used): O/E at the risky end and within-month AUC", struct,
           "Computed only from claims before each claim's intimation date. Bins are quintiles (or counts); the risky end is the "
           "highest or lowest bin, whichever side the AUC points to.")
keep_table("structure_bins", "Structure-only signals: every bin", struct_bins)

fig, ax = plt.subplots(figsize=(9.5, 0.42 * len(struct) + 1.2))
s2 = struct.dropna(subset=["riskiest_bin_oe"]).iloc[::-1]
yy = np.arange(len(s2))
x = s2.riskiest_bin_oe.to_numpy(float); lo = s2.riskiest_bin_lo.to_numpy(float)
hi = s2.riskiest_bin_hi.to_numpy(float)
ax.barh(yy, x - 1, left=1, height=0.55, color=BLUE)
ax.errorbar(x, yy, xerr=[x - lo, hi - x], fmt="none", ecolor=INK2, elinewidth=1, capsize=0)
for yv, xv, h_, a in zip(yy, x, hi, s2.auc_within_month):
    ax.text(np.nanmax([h_, xv, 1.0]) + 0.02, yv, f"{xv:.2f}×  (AUC {a:.2f})", va="center", fontsize=9, color=INK)
ax.set_xlim(right=np.nanmax(np.r_[hi, x, 1.0]) + 0.35)
ax.axvline(1, color=GRAY, lw=1, ls="--")
ax.set_yticks(yy); ax.set_yticklabels(s2.signal, fontsize=9)
ax.set_xlabel("discrepancy O/E at the risky end (1 = month average)")
save_fig(fig, "s06_structure_signals", "Label-free graph patterns that point to discrepancy",
         "Each bar: claims in the risky-end quintile (or count group) of the pattern, test pool. AUC = within-month; no labels used to build the pattern.")
NUM["structure_top"] = struct.head(5)[["feature", "riskiest_bin", "riskiest_bin_claims", "riskiest_bin_oe", "auc_within_month"]].to_dict("records")

# COMMAND ----------

# FWA-G-S07 | RINGS: agent–hospital communities from 2022 – Feb 2024 structure, scored on 2025–26 labels
ring_ok = False
if RUN_RINGS:
    try:
        import networkx as nx
        pre = spark.sql(f"""
            SELECT agent_code, hospital_code, COUNT(*) AS n
            FROM {CAT}.fwa_g_claim_ctx
            WHERE t < DATE'{KNOW_CUT}' AND agent_code IS NOT NULL AND hospital_code IS NOT NULL
              AND NOT is_house_seller AND NOT is_aggregator_hospital
            GROUP BY 1, 2""").toPandas()
        na = pre.groupby("agent_code").n.transform("sum"); nh = pre.groupby("hospital_code").n.transform("sum")
        pre["share_a"] = pre.n / na; pre["lift"] = (pre.n / na) / (nh / pre.n.sum())
        strong = pre[(pre.n >= RING_MIN_CLAIMS) & (pre.share_a >= RING_MIN_SHARE) & (pre.lift >= RING_MIN_LIFT)]
        G = nx.Graph()
        for a, h, w in strong[["agent_code", "hospital_code", "n"]].itertuples(index=False):
            G.add_edge("A:" + str(a), "H:" + str(h), weight=float(w))
        try:
            comms = nx.community.louvain_communities(G, weight="weight", seed=SEED)
        except AttributeError:
            comms = nx.community.greedy_modularity_communities(G, weight="weight")
        node_comm = {nd: i for i, c in enumerate(comms) for nd in c}
        cinfo = pd.DataFrame([dict(ring=i, agents=sum(nd.startswith("A:") for nd in c),
                                   hospitals=sum(nd.startswith("H:") for nd in c),
                                   pre_claims=int(G.subgraph(c).size(weight="weight"))) for i, c in enumerate(comms)])
        rings = cinfo[(cinfo.agents >= 2) & (cinfo.hospitals >= 1)]

        def ring_of(frame):
            ca = ("A:" + frame.agent_code.astype(str)).map(node_comm)
            ch = ("H:" + frame.hospital_code.astype(str)).map(node_comm)
            return ca.where((ca == ch) & ca.isin(rings.ring))

        pre_lab = df[df.t < pd.Timestamp(KNOW_CUT)].copy(); pre_lab["ring"] = ring_of(pre_lab)
        T["ring"] = ring_of(T)
        a = pre_lab.dropna(subset=["ring"]).groupby("ring").agg(pre_labelled=("y", "size"), pre_discrepant=("y", "sum"))
        b = T.dropna(subset=["ring"]).groupby("ring").agg(post_labelled=("y", "size"), post_discrepant=("y", "sum"),
                                                          post_expected=("p_month", "sum"))
        rt = rings.set_index("ring").join(a).join(b).fillna(0).reset_index()
        rt["ring"] = rt["ring"].astype(int)
        rt["pre_rate_shrunk"] = (rt.pre_discrepant + 10 * 0.4) / (rt.pre_labelled + 10)
        rt["post_oe"] = np.where(rt.post_expected > 0, rt.post_discrepant / rt.post_expected.replace(0, np.nan), np.nan).round(2)
        scored = rt[rt.pre_labelled >= 5].copy()
        if len(scored) >= 6:
            scored["tier"] = pd.qcut(scored.pre_rate_shrunk.rank(method="first"), 3, labels=["low", "middle", "high"]).astype(str)
        else:
            scored["tier"] = "all"
        rt = rt.merge(scored[["ring", "tier"]], on="ring", how="left")
        rt["tier"] = rt["tier"].fillna("no earlier labels")
        T["ring_tier"] = T.ring.map(rt.set_index("ring").tier).fillna("not in a ring")
        tier_rows = []
        for tname in ["high", "middle", "low", "all", "no earlier labels", "not in a ring"]:
            g = T[T.ring_tier == tname]
            if len(g):
                r = oe_row(g); r.update(ring_tier=tname, rings=int((rt.tier == tname).sum()) if tname != "not in a ring" else 0)
                tier_rows.append(r)
        tiers = pd.DataFrame(tier_rows)[["ring_tier", "rings", "claims", "discrepant", "pos_rate", "oe", "oe_lo", "oe_hi"]]
        hn = spark.table(f"{CAT}.fwa_g_node_hospital").select("hospital_code", "hospital_name", "city").toPandas()
        hname = dict(zip(hn.hospital_code.astype(str), hn.hospital_name.astype(str)))
        hcity = dict(zip(hn.hospital_code.astype(str), hn.city.astype(str)))

        def ring_hosp(i):
            hs = [nd[2:] for nd in comms[int(i)] if nd.startswith("H:")]
            hs = sorted(hs, key=lambda h: -G.degree("H:" + h, weight="weight"))[:3]
            return "; ".join(f"{hname.get(h, h)[:30]} ({hcity.get(h, '')})" for h in hs)

        top = rt[rt.pre_labelled >= 5].sort_values("pre_rate_shrunk", ascending=False).head(10).copy()
        top["top_hospitals"] = top.ring.map(ring_hosp)
        top = top[["ring", "agents", "hospitals", "top_hospitals", "pre_claims", "pre_labelled", "pre_discrepant",
                   "pre_rate_shrunk", "post_labelled", "post_discrepant", "post_oe"]].round(2)
        NUM["rings"] = dict(strong_ties=int(len(strong)), rings=int(len(rings)),
                            test_claims_in_rings=int(T.ring.notna().sum()),
                            tiers=tiers[["ring_tier", "rings", "claims", "oe", "oe_lo", "oe_hi"]].to_dict("records"))
        keep_table("ring_tiers", "Rings found in 2022 – Feb 2024: discrepancy O/E in 2025–26 by earlier ring risk", tiers,
                   f"{len(rings)} rings (≥2 agents) from {len(strong):,} strong agent→hospital ties "
                   f"(≥{RING_MIN_CLAIMS} claims, ≥{int(RING_MIN_SHARE*100)}% of the agent's claims, lift ≥ {RING_MIN_LIFT}).")
        keep_table("ring_top", "Top 10 rings by earlier discrepancy rate", top)

        fig, ax = plt.subplots(figsize=(8, 3.4))
        tt = tiers[tiers.claims >= 30].iloc[::-1]; yy = np.arange(len(tt))
        x = tt.oe.to_numpy(float)
        ax.barh(yy, x - 1, left=1, height=0.55, color=[ORANGE if t_ in ("high",) else BLUE for t_ in tt.ring_tier])
        ax.errorbar(x, yy, xerr=[x - tt.oe_lo.to_numpy(float), tt.oe_hi.to_numpy(float) - x], fmt="none", ecolor=INK2, elinewidth=1)
        for yv, xv, h_, n_ in zip(yy, x, tt.oe_hi.to_numpy(float), tt.claims):
            ax.text(np.nanmax([h_, xv, 1.0]) + 0.02, yv, f"{xv:.2f}×  (n={n_:,})", va="center", fontsize=9)
        ax.set_xlim(right=np.nanmax(np.r_[tt.oe_hi.to_numpy(float), x, 1.0]) + 0.4)
        ax.axvline(1, color=GRAY, lw=1, ls="--"); ax.set_yticks(yy); ax.set_yticklabels(tt.ring_tier)
        ax.set_xlabel("2025–26 discrepancy O/E"); ax.set_ylabel("ring risk tier (from 2022 – Feb 2024)")
        save_fig(fig, "s07_ring_tiers", "Rings found from old referral patterns stay hot",
                 "Ring = Louvain community on strong agent→hospital ties before the cut; claims counted when agent and hospital are in the same ring.")

        draw = rt[(rt.pre_labelled >= 5) & (rt.agents >= 3)].sort_values("pre_rate_shrunk", ascending=False).head(2)
        if len(draw):
            fig, axs = plt.subplots(1, len(draw), figsize=(6.5 * len(draw), 5.2))
            axs = np.atleast_1d(axs)
            for ax, (_, r) in zip(axs, draw.iterrows()):
                sg = G.subgraph(comms[int(r.ring)])
                pos = nx.spring_layout(sg, seed=SEED, weight="weight", k=0.9)
                wmax = max(d_["weight"] for _, _, d_ in sg.edges(data=True))
                nx.draw_networkx_edges(sg, pos, ax=ax, edge_color="#bdbdbd",
                                       width=[0.6 + 3.5 * d_["weight"] / wmax for _, _, d_ in sg.edges(data=True)])
                ag = [nd for nd in sg if nd.startswith("A:")]; hs = [nd for nd in sg if nd.startswith("H:")]
                nx.draw_networkx_nodes(sg, pos, nodelist=ag, node_color=BLUE, node_size=160, ax=ax, edgecolors="white")
                nx.draw_networkx_nodes(sg, pos, nodelist=hs, node_color=ORANGE, node_shape="s", node_size=260, ax=ax, edgecolors="white")
                nx.draw_networkx_labels(sg, pos, labels={nd: (hname.get(nd[2:], nd[2:])[:22] if nd.startswith("H:") else nd[2:])
                                                         for nd in sg}, font_size=7, ax=ax)
                ax.set_title(f"Ring {int(r.ring)}: {int(r.agents)} agents, {int(r.hospitals)} hospital{'s' if r.hospitals > 1 else ''} · "
                             f"earlier rate {r.pre_rate_shrunk:.2f} · 2025–26 O/E {r.post_oe}", fontsize=9)
                ax.axis("off")
            save_fig(fig, "s07_ring_pictures", "What a ring looks like",
                     "Blue circles = agent codes, orange squares = hospitals; edge width = claims 2022 – Feb 2024.")
        ring_ok = True
    except Exception as e:
        import traceback; traceback.print_exc()
        print("S07 skipped (the rest of the notebook still runs):", repr(e)[:300])
NUM["rings_ran"] = ring_ok

# COMMAND ----------

# FWA-G-S08 | QUICK ABLATION (preview, not the final v2): claim row only vs + graph structure vs + graph history
import xgboost as xgb

L0_NUM = ["age_candidate", "days_from_term_start", "expected_stay_days", "planned", "sum_insured", "renewal_years", "number_of_members"]
L0_CAT = ["claim_category", "network_status", "admission_type", "icd_level1", "product_code", "business_type",
          "pricing_zone", "policy_term", "stp_nstp", "family_type", "gender", "relationship", "is_proposer"]
L0 = L0_NUM + L0_CAT
STRUCT_SUFFIX = ("n_prior", "n_365", "n_90", "early90_share", "nb_share", "days_since_prev")
LABEL_SUFFIX = ("lab_known", "pos_known", "rate_known")
PREFIXES = [p for p, _, _ in REL]
G_STRUCT = [f"{p}_{s}" for p in PREFIXES for s in STRUCT_SUFFIX if f"{p}_{s}" in df.columns] + \
           [c for c in ["pair_share", "pair_lift", "hosp_growth", "agt_claims_per_100_pol", "agt_pol_12m", "same_stay_prior"] if c in df.columns]
G_LABEL = [f"{p}_{s}" for p in PREFIXES for s in LABEL_SUFFIX if f"{p}_{s}" in df.columns]
FSETS = {"F0 claim row only": L0, "F1 + graph structure": L0 + G_STRUCT, "F2 + graph history (A25)": L0 + G_STRUCT + G_LABEL}

tr = df[(df.t >= TRAIN_START) & (df.t < VAL_START)]
va = df[(df.t >= VAL_START) & (df.t < MODEL_TEST_START)]
te = df[df.t >= MODEL_TEST_START].copy()
print(f"train {len(tr):,} ({tr.y.mean():.3f}) | val {len(va):,} ({va.y.mean():.3f}) | test {len(te):,} ({te.y.mean():.3f})")

CATS = {}
for c in L0_CAT:
    vc = tr[c].astype("string").fillna("MISSING").value_counts()
    CATS[c] = sorted(set(vc[vc >= 30].index) | {"OTHER", "MISSING"})


def matrix(frame, cols):
    X = pd.DataFrame(index=frame.index)
    for c in cols:
        if c in CATS:
            s = frame[c].astype("string").fillna("MISSING")
            X[c] = pd.Categorical(s.where(s.isin(CATS[c]), "OTHER"), categories=CATS[c])
        else:
            X[c] = pd.to_numeric(frame[c], errors="coerce").astype(float)
    return X


PARAMS = dict(objective="binary:logistic", eval_metric="aucpr", eta=0.05, max_depth=5, subsample=0.8,
              colsample_bytree=0.8, min_child_weight=5, tree_method="hist", max_cat_to_onehot=1, seed=SEED, nthread=-1)
res, SC, MODELS = [], {}, {}
for name, cols in FSETS.items():
    dtr = xgb.DMatrix(matrix(tr, cols), label=tr.y, enable_categorical=True)
    dva = xgb.DMatrix(matrix(va, cols), label=va.y, enable_categorical=True)
    dte = xgb.DMatrix(matrix(te, cols), enable_categorical=True)
    bst = xgb.train(PARAMS, dtr, num_boost_round=2000, evals=[(dva, "val")], early_stopping_rounds=100, verbose_eval=False)
    it = (0, bst.best_iteration + 1)
    s_va, s_te = bst.predict(dva, iteration_range=it), bst.predict(dte, iteration_range=it)
    thr = max(np.unique(np.round(s_va, 3)), key=lambda q: ((s_va >= q) == va.y.to_numpy()).mean())   # best val accuracy
    row = dict(model=name, features=len(cols), trees=it[1],
               pr_auc=round(ap_np(te.y, s_te), 4), roc_auc=round(auc_np(te.y, s_te), 4),
               auc_within_month=round(within_auc(te.y, s_te, te.t_month)[0], 4),
               auc_within_hospital=round(within_auc(te.y, s_te, te.hospital_code, min_n=10)[0], 4),
               accuracy=round(float(((s_te >= thr) == te.y.to_numpy()).mean()), 4))
    for a in ALERT_SHARES:
        k = int(round(a * len(te))); top = np.argsort(-s_te)[:k]
        tp = te.y.to_numpy()[top].sum()
        row[f"recall@{int(a*100)}%"] = round(tp / te.y.sum(), 4); row[f"precision@{int(a*100)}%"] = round(tp / k, 4)
    res.append(row); SC[name] = s_te; MODELS[name] = (bst, cols, it, dte)
abl = pd.DataFrame(res)
abl["trivial_accuracy"] = round(max(te.y.mean(), 1 - te.y.mean()), 4)
keep_table("ablation", "Quick ablation on 2026 test claims (preview, fixed parameters)", abl,
           f"Train {TRAIN_START}..{VAL_START}, validation to {MODEL_TEST_START}, test after. Stage 1 view: no amounts. "
           "AUC within hospital = can the model rank claims inside the same hospital (guards against 'bad hospital' only).")

base, graph_models = "F0 claim row only", ["F1 + graph structure", "F2 + graph history (A25)"]
best_g = max(graph_models, key=lambda m: abl.set_index("model").loc[m, "pr_auc"])
A = 0.3; k = int(round(A * len(te)))
flag0 = np.zeros(len(te), bool); flag0[np.argsort(-SC[base])[:k]] = True
flagg = np.zeros(len(te), bool); flagg[np.argsort(-SC[best_g])[:k]] = True
yte = te.y.to_numpy().astype(bool)
caught = yte & flagg & ~flag0
NUM["ablation"] = abl.to_dict("records")
NUM["graph_caught"] = dict(model=best_g, alert_share=A, caught_by_graph_only=int(caught.sum()),
                           lost_by_graph=int((yte & flag0 & ~flagg).sum()),
                           true_positives_graph=int((yte & flagg).sum()), true_positives_base=int((yte & flag0).sum()))
print("graph-caught at 30% alert:", NUM["graph_caught"])

# where does the evidence come from? mean |SHAP| share by relation (best graph model, test claims)
bst, cols, it, dte = MODELS[best_g]
contrib = bst.predict(dte, pred_contribs=True, iteration_range=it)[:, :-1]


def family(c):
    if c in L0:
        return "Claim row (L0)"
    if c == "same_stay_prior":
        return REL_NAME["mem"]
    return REL_NAME.get(c.split("_", 1)[0], "other")


fam = pd.DataFrame({"feature": cols, "mean_abs_shap": np.abs(contrib).mean(0).astype(float)})
fam["family"] = fam.feature.map(family)
famshare = fam.groupby("family").mean_abs_shap.sum().sort_values(ascending=False)
famshare = (100 * famshare.astype(float) / float(famshare.sum())).round(1).reset_index().rename(columns={"mean_abs_shap": "share_pct"})
NUM["shap_family_share"] = famshare.to_dict("records")
keep_table("shap_family", f"Where the evidence comes from ({best_g}): share of mean |SHAP|", famshare)
keep_table("shap_top_features", "Top 25 features by mean |SHAP|",
           fam.sort_values("mean_abs_shap", ascending=False).head(25).round(4))

fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.2), gridspec_kw={"width_ratios": [1, 1], "wspace": 0.75})
ax = axs[0]
yy = np.arange(len(abl))[::-1]
ax.barh(yy, abl.pr_auc, height=0.55, color=[GRAY, BLUE, ORANGE][:len(abl)])
for yv, v in zip(yy, abl.pr_auc):
    ax.text(v + 0.01, yv, f"{v:.3f}", va="center", fontsize=9)
ax.set_yticks(yy)
ax.set_yticklabels([f"{m_}\nwithin-hospital AUC {wh:.2f}" for m_, wh in zip(abl.model, abl.auc_within_hospital)], fontsize=9)
ax.set_xlim(0, min(1.0, abl.pr_auc.max() + 0.12))
ax.set_xlabel("PR-AUC on 2026 test claims"); ax.set_title("Adding the graph to the same model")
ax = axs[1]
fs = famshare.iloc[::-1]; yy = np.arange(len(fs))
ax.barh(yy, fs.share_pct, height=0.55, color=[GRAY if f_ == "Claim row (L0)" else BLUE for f_ in fs.family])
for yv, v in zip(yy, fs.share_pct):
    ax.text(v + 0.5, yv, f"{v:.0f}%", va="center", fontsize=9)
ax.set_yticks(yy); ax.set_yticklabels(fs.family, fontsize=9); ax.set_xlabel("share of model evidence (mean |SHAP|)")
ax.set_title("Where the evidence comes from")
save_fig(fig, "s08_ablation", "Does the graph improve the model?",
         f"Same XGBoost settings for all three. Gray = claim row only. Evidence shares from '{best_g}'.")

# case candidates for case files (internal only: full claim numbers stay in this table, never in the hand-back)
gi = np.flatnonzero(caught)
gcols = [i for i, c in enumerate(cols) if c not in L0]
cards = []
for i in gi[np.argsort(-SC[best_g][gi])][:25]:
    top3 = sorted(gcols, key=lambda j: -contrib[i, j])[:3]
    cards.append(dict(claim_no=te.claim_no.iloc[i], intimation_month=te.t_month.iloc[i],
                      score_base=round(float(SC[base][i]), 3), score_graph=round(float(SC[best_g][i]), 3),
                      reason_1=f"{cols[top3[0]]} = {te[cols[top3[0]]].iloc[i]}", reason_2=f"{cols[top3[1]]} = {te[cols[top3[1]]].iloc[i]}",
                      reason_3=f"{cols[top3[2]]} = {te[cols[top3[2]]].iloc[i]}"))
cards = pd.DataFrame(cards)
try:
    spark.createDataFrame(cards.astype(str)).write.mode("overwrite").option("overwriteSchema", "true") \
         .saveAsTable(f"{CAT}.fwa_g_story_graph_caught_internal")
except Exception as e:
    print("note: could not save case candidates ->", str(e)[:200])
display(cards)

# COMMAND ----------

# FWA-G-S09 | GO / NO-GO scorecard (gates fixed in S00 before looking at results)
m_ = mem[(mem["mode"] == "memory") & (mem.top_claims >= GATE_MEMORY_N)]
g1_rel = m_[(m_.top_oe >= GATE_MEMORY_OE) & (m_.top_lo >= GATE_MEMORY_LO)]
g1 = len(g1_rel) > 0
s_ = struct[(struct.riskiest_bin_claims.fillna(0) >= 200) & (struct.riskiest_bin_oe >= GATE_STRUCT_OE)
            & (struct.riskiest_bin_lo >= GATE_STRUCT_LO) & (struct.auc_within_month >= GATE_STRUCT_AUC)]
g2 = len(s_) >= GATE_STRUCT_K
a_ = abl.set_index("model")
gain = float(a_.loc[best_g, "pr_auc"] - a_.loc[base, "pr_auc"])
g3 = (gain >= GATE_MODEL_PRAUC_GAIN) and (a_.loc[best_g, "auc_within_hospital"] >= GATE_MODEL_WITHIN_HOSP_AUC)
if g1 and g2 and g3:
    verdict = "GO — the graph carries signal that persists, works without labels and improves the model: build the GNN (v3) with v2 XGBoost as the bar."
elif (g1 or g2) and not g3:
    verdict = "PARTIAL — the graph carries real, explainable signal but the quick model gain is small: keep graph features in v2, run the full v2 ablation; GNN only if v2 gains."
elif g3 and not (g1 or g2):
    verdict = ("CHECK — the model gains but each single signal test is below the bar: the gain may come from many weak "
               "signals combined, or from a leak. Run the leak checks (drop-one, by label source) before presenting the gain.")
else:
    verdict = "NO-GO for the GNN — no clear graph signal on this data: keep XGBoost on claim features; use the graph for investigation views only."
score = pd.DataFrame([
    dict(gate="G1 memory test", rule=f"some relation: top-third O/E ≥ {GATE_MEMORY_OE}, lower CI ≥ {GATE_MEMORY_LO}, n ≥ {GATE_MEMORY_N}",
         result=", ".join(f"{r.relation} {r.top_oe}" for r in g1_rel.itertuples()) or "none", passed=g1),
    dict(gate="G2 structure-only", rule=f"≥ {GATE_STRUCT_K} patterns: risky-end O/E ≥ {GATE_STRUCT_OE} (lower CI ≥ {GATE_STRUCT_LO}) and AUC ≥ {GATE_STRUCT_AUC}",
         result=", ".join(s_.feature) or "none", passed=g2),
    dict(gate="G3 model", rule=f"PR-AUC gain ≥ {GATE_MODEL_PRAUC_GAIN} and within-hospital AUC ≥ {GATE_MODEL_WITHIN_HOSP_AUC}",
         result=f"gain {gain:+.3f} ({best_g}), within-hospital AUC {a_.loc[best_g, 'auc_within_hospital']}", passed=g3)])
NUM["scorecard"] = score.to_dict("records"); NUM["verdict"] = verdict
keep_table("scorecard", "Go / no-go scorecard", score, verdict)
print(verdict)

# COMMAND ----------

# FWA-G-S10 | write the HTML report (self-contained, opens offline) + story_numbers.json
def html_table(frame, max_rows=30):
    return frame.head(max_rows).to_html(index=False, border=0, classes="t", na_rep="",
                                        float_format=lambda v: f"{v:,.3f}" if abs(v) < 10 else f"{v:,.1f}")


sections = []
fig_by_key = {f["key"]: f for f in FIGS}
ORDER = [("glance", None, "What we built"),
         ("coverage", None, "How much of the stream the graph can see"),
         ("memory_test", "s04_memory_test", "1 · Fraud remembers its neighbours (memory test)"),
         ("concentration", "s05_concentration", "2 · Discrepancy is concentrated beyond chance"),
         ("hidden_managers", None, "3 · Teams that look clean seller by seller but are hot together"),
         ("structure_signals", "s06_structure_signals", "4 · Patterns that need no labels"),
         ("ring_tiers", "s07_ring_tiers", "5 · Rings found from old referral patterns"),
         ("ring_top", "s07_ring_pictures", "5b · The top rings"),
         ("ablation", "s08_ablation", "6 · Does the graph improve the model?"),
         ("shap_family", None, "6b · Where the model's evidence comes from"),
         ("scorecard", None, "Decision")]
for tkey, fkey, head in ORDER:
    if tkey not in TABLES and (fkey is None or fkey not in fig_by_key):
        continue
    parts = [f"<h2>{head}</h2>"]
    if fkey and fkey in fig_by_key:
        f = fig_by_key[fkey]
        parts.append(f"<p class='cap'><b>{f['title']}.</b> {f['caption']}</p><img src='data:image/png;base64,{f['b64']}'/>")
    if tkey in TABLES:
        t = TABLES[tkey]
        if t["caption"]:
            parts.append(f"<p class='cap'>{t['caption']}</p>")
        parts.append(html_table(t["df"]))
    sections.append("<section>" + "".join(parts) + "</section>")

CSS = """body{font-family:Segoe UI,Arial,sans-serif;color:#191919;max-width:1100px;margin:24px auto;padding:0 16px;line-height:1.45}
h1{font-size:22px;margin-bottom:4px} h2{font-size:17px;margin-top:28px;border-bottom:1px solid #e5e5e5;padding-bottom:4px}
.cap{color:#666;font-size:13px} img{max-width:100%;margin:6px 0}
table.t{border-collapse:collapse;font-size:12px;margin:8px 0} .t th{background:#f4f4f4;text-align:left}
.t th,.t td{padding:4px 8px;border-bottom:1px solid #eee} .note{background:#f7f7f7;border-left:3px solid #9c9c9c;padding:8px 12px;font-size:13px}
.verdict{font-size:15px;font-weight:600;padding:10px 12px;background:#eef5fd;border-left:4px solid #257de0}"""
caveats = (f"<div class='note'><b>Read with:</b> labels exist only for reviewed claims (43% positive), so results describe "
           f"which reviewed claims turn out discrepant. Label-known date assumed = discharge + {LABEL_LAG_DAYS} days (A25); the memory "
           f"test does not depend on it (12-month gap). Expected = the month's positive share. Sales hierarchy = current mapping, "
           f"not at issuance. House / channel seller codes and 4 aggregator hospital codes are excluded from agent, pair and ring "
           f"views. Codes are shown, person names never. Built {dt.date.today()}.</div>")
html = (f"<!doctype html><html><head><meta charset='utf-8'><title>FWA graph signal check</title><style>{CSS}</style></head><body>"
        f"<h1>Does the claims graph carry FWA signal?</h1><p class='cap'>GNN_FWA · fwa_g tables · notebook 21</p>"
        f"<p class='verdict'>{verdict}</p>{caveats}{''.join(sections)}</body></html>")
html_path = os.path.join(OUT_DIR, f"fwa_graph_signal_report_{dt.date.today():%Y%m%d}.html")
open(html_path, "w", encoding="utf-8").write(html)


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if (o != o) else round(float(o), 4)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


json.dump(_clean(NUM), open(os.path.join(OUT_DIR, "story_numbers.json"), "w"), indent=2, default=str)
print("report:", html_path)
print("numbers:", os.path.join(OUT_DIR, "story_numbers.json"))
displayHTML(html)

# COMMAND ----------

# FWA-G-S10b | hand-back block: aggregates only (paste the printed text into fwa_g_story_handback_<date>.md)
print("## Numbers (story_numbers.json)\n```json\n" + json.dumps(_clean(NUM), indent=1, default=str)[:20000] + "\n```")
for key in ["coverage", "memory_test", "concentration", "structure_signals", "ring_tiers", "ablation", "shap_family", "scorecard"]:
    if key in TABLES:
        print(f"\n### {TABLES[key]['title']}\n" + md_table(TABLES[key]["df"]))
print("\n### hidden managers: count only (codes are in fwa_g_story_hidden_managers)\n", NUM.get("hidden_managers"))
