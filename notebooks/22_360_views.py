# Databricks notebook source
# MAGIC %md
# MAGIC # 22 · 360 views: hospital, seller (+ managers), branch, claim — cells FWA-V-00 … V-09
# MAGIC
# MAGIC **What this does.** Builds simple, label-free review lenses. Every lens is a **lift against fair peers**:
# MAGIC *"this hospital's bill for this diagnosis group is 1.8× other hospitals in the same city"*.
# MAGIC Labels are used **once**, at the end (V-07), only to check how reviewed claims fall in the flagged groups.
# MAGIC
# MAGIC | Cell | What it gives |
# MAGIC |---|---|
# MAGIC | V-01 | **Data-quality gate**: fill % of every input; a lens runs only if all its inputs are ≥ 70 % filled with valid values |
# MAGIC | V-02 | Hospital 360 vs same-city hospitals (diagnosis mix, bill, stay, new-business share, early claims, growth, deduction on paid claims) |
# MAGIC | V-03 | Seller 360 vs same branch **and** same sub-channel (first-year claim rate, early claims, out-of-city treatment, seller → hospital funnelling) |
# MAGIC | V-04 | Manager roll-up (first manager above the front-line seller) |
# MAGIC | V-05 | Branch 360 vs same sub-channel (+ branch × diagnosis mix and bill) |
# MAGIC | V-06 | Claim 360: 9 yes/no review signals → signal score (same-stay signal on hold) |
# MAGIC | V-07 | Discrepancy check: flagged vs rest — claims, % reviewed, % of reviewed found discrepant |
# MAGIC | V-08 | HTML report + PNG charts + numbers JSON into `OUT_DIR`, copied to `VOL_DIR` |
# MAGIC | V-09 | Hand-back block (aggregates only) |
# MAGIC
# MAGIC **Reads:** `fwa_g_claim_ctx`, `fwa_g_feat_graph_v0` (notebook 20), `fwa_g_node_claim`, `fwa_g_claim_enrich_v0`,
# MAGIC `fwa_g_node_hospital`, `fwa_g_node_member`, `fwa_g_node_branch`, `fwa_g_member_health_versions`, `fwa_g_seller_exposure`.
# MAGIC **Writes:** only `fwa_g_360_*` tables, `OUT_DIR`, `VOL_DIR`.
# MAGIC
# MAGIC **Lift** = this entity's rate ÷ its peers' rate. **Adjusted lift** = (count + 1) ÷ (expected count + 1): it stops
# MAGIC "5 out of 5" from topping a list. Codes and hospital / branch names are shown; person names never.

# COMMAND ----------

# FWA-V-00 | parameters (change values only here)
import os, re, io, json, base64, shutil, datetime as dt
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CAT = "abhi_bi_platform_prod.ga"
OUT_DIR = "/tmp/views_360_out"     # local driver disk (workspace folders are not writable)
VOL_DIR = ""                       # REQUIRED for the copy in V-08, e.g. "/Volumes/abhi_bi_platform_prod/ga/<volume>/<folder>/views_360"

VIEW_START, VIEW_END = "2025-03-01", "2026-08-31"       # claims looked at by the 360 views (same period as PMS labels)
COHORT_START, COHORT_END = "2022-01-01", "2025-08-31"   # policies for the first-year claim rate (each has a full year)
FILL_MIN = 70.0                                          # data-quality gate, % of rows with a valid value

NEW_BUSINESS = ["NEW BUSINESS"]            # business_type values (upper case) = fresh policies (F01-CHK: 'New Business')
PORT_ROLLOVER = ["ROLL OVER"]              # business_type values = port / rollover (F01-CHK: 'Roll Over')
AGGREGATOR_HOSPITALS = ["OP2290157118", "OP2286680358", "HS2396214018", "OP2285987280"]   # platforms, not hospitals

MIN_HOSP_CLAIMS = 20       # a hospital / branch / seller rate is judged only with >= this many claims
MIN_CELL = 10              # hospital x diagnosis (or branch x diagnosis) cell needs >= this many claims
MIN_PEER_CELL = 30         # the peer group's cell needs >= this many claims for a median
MIN_SELLER_POLICIES = 30   # first-year claim rate needs >= this many new policies sold
RED_SHARE = 1.5            # adjusted lift on a share (new business, early claims, out of city, first-year rate)
RED_MIX = 2.0              # adjusted lift on diagnosis mix
RED_COST = 1.5             # median bill vs peers' median bill, same diagnosis group
RED_STAY = 1.5             # median stay vs peers' median stay, same diagnosis group
RED_GROWTH = 2.0           # last 6 months vs previous 6, divided by the city's own growth
RED_DEDUCTION_PTS = 10.0   # deduction on paid claims, percentage points above the city median
FUNNEL_MIN_CITY, FUNNEL_MIN_PAIR, FUNNEL_TOP_PCT = 10, 5, 1.0   # seller->hospital funnelling: top 1 % of eligible pairs

EARLY_DAYS = 90            # "early claim" = intimated within 90 days of the policy start
SIG_BILL_X = 1.5           # S2: bill >= 1.5x city median for its diagnosis group
SIG_STAY_X, SIG_STAY_EXTRA = 2.0, 3   # S3: stay >= 2x city median AND >= 3 days more
SIG_MEMBER_CLAIMS_365 = 3  # S7: member had >= 3 claims in the 365 days before
SAME_STAY_ON = False       # S4 on hold until child-claim numbering is checked

# Chronic conditions, ICD-10 3-character codes (version 1; sources: AHRQ CCIR, CMS CCW 30 conditions, IRDAI PED examples)
CHRONIC_ICD = {
    "Diabetes": "E10-E14", "Hypertension": "I10-I15", "Ischaemic heart disease": "I20-I25",
    "Atrial fibrillation": "I48", "Heart failure": "I50", "Stroke and after-effects": "I60-I69",
    "Chronic kidney disease": "N18", "COPD": "J41-J44", "Asthma": "J45", "High cholesterol": "E78",
    "Thyroid": "E00-E07", "Obesity": "E66", "Chronic liver disease": "K70,K73,K74", "Chronic hepatitis": "B18",
    "Cancer": "C00-C97", "Epilepsy": "G40", "Parkinson's": "G20", "Dementia": "G30,F00-F03",
    "Rheumatoid arthritis": "M05-M06", "Osteoarthritis": "M15-M19", "Depression": "F32-F33",
    "Schizophrenia": "F20", "HIV": "B20-B24",
}
CITY_ALIASES = {"gurgaon": "gurugram", "bangalore": "bengaluru", "bombay": "mumbai", "calcutta": "kolkata",
                "madras": "chennai", "new delhi": "delhi"}

if not VOL_DIR.strip():
    print(">>> VOL_DIR is empty. Add the volume path in this cell (e.g. /Volumes/<catalog>/<schema>/<volume>/views_360).")
    print(">>> Everything still runs; only the copy in V-08 waits for the path.")
elif not VOL_DIR.startswith("/Volumes/"):
    print(f">>> VOL_DIR must start with /Volumes/  (got '{VOL_DIR}'). Fix it before V-08.")
os.makedirs(OUT_DIR, exist_ok=True)
print("outputs ->", OUT_DIR, "| copy to ->", VOL_DIR or "(VOL_DIR not set)")

# COMMAND ----------

# FWA-V-00b | helpers
BLUE, ORANGE, GRAY, INK, INK2 = "#257de0", "#f47230", "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "font.size": 10, "axes.edgecolor": "#cccccc",
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#ececec",
                     "axes.axisbelow": True, "legend.frameon": False, "axes.titlesize": 11, "axes.titleweight": "bold"})
FIGS, TABLES, NUM = [], {}, {}


def keep(key, title, frame, caption="", save=True, show=True):
    """Remember a result table for the report; save it as fwa_g_360_<key>."""
    TABLES[key] = dict(title=title, df=frame.copy(), caption=caption)
    if save:
        try:
            spark.createDataFrame(_spark_safe(frame)).write.mode("overwrite").option("overwriteSchema", "true") \
                 .saveAsTable(f"{CAT}.fwa_g_360_{key}")
        except Exception as e:
            print("note: table", key, "not saved ->", str(e)[:160])
    if show:
        display(frame.head(50))


def _spark_safe(frame):
    """object / mixed columns -> plain str or None (Spark cannot infer pandas NA in mixed columns)."""
    f = frame.copy()
    f.columns = [re.sub(r"[^0-9a-zA-Z_]", "_", str(c)) for c in f.columns]
    for c in f.columns:
        if f[c].dtype == object or str(f[c].dtype) in ("string", "boolean"):
            vals = f[c].map(lambda v: None if (v is None or v is pd.NA or (isinstance(v, float) and np.isnan(v))) else str(v))
            f[c] = vals if vals.notna().any() else ""
    return f


def save_fig(fig, key, title, caption):
    fig.savefig(os.path.join(OUT_DIR, f"{key}.png"), bbox_inches="tight", facecolor="white")
    buf = io.BytesIO(); fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white")
    FIGS.append(dict(key=key, title=title, caption=caption, b64=base64.b64encode(buf.getvalue()).decode()))
    plt.close(fig)


def adj_lift(count, n, peer_rate):
    """(count + 1) / (n * peer_rate + 1): lift with a small-number guard."""
    return (count + 1.0) / (n * peer_rate + 1.0)


def expand_codes(spec):
    """'E10-E14,E66' -> {'E10','E11','E12','E13','E14','E66'} (same letter in a range)."""
    out = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            for k in range(int(a[1:]), int(b[1:]) + 1):
                out.add(f"{a[0]}{k:02d}")
        else:
            out.add(part)
    return out


CHRONIC_CODES = set().union(*[expand_codes(v) for v in CHRONIC_ICD.values()])
print("chronic ICD-10 3-character codes:", len(CHRONIC_CODES))

# COMMAND ----------

# FWA-V-01a | claim frame for the view period (one row per claim, every input the lenses need)
NB_SQL = ", ".join(f"'{v}'" for v in NEW_BUSINESS)
PORT_SQL = ", ".join(f"'{v}'" for v in PORT_ROLLOVER)
FRAME_SQL = f"""
WITH hv AS (   -- first health record per member + policy (PED as first written)
    SELECT UPPER(TRIM(CAST(member_code AS STRING))) AS member_key, policy_id,
           1 AS has_health, MIN_BY(pre_existing_disease, updated_at) AS ped_first
    FROM {CAT}.fwa_g_member_health_versions
    GROUP BY 1, 2
)
SELECT x.claim_id, x.claim_no, x.t, x.t_month, x.member_code, CAST(x.hospital_code AS STRING) AS hospital_code,
       x.term_id, x.policy_id, x.term_start, UPPER(TRIM(x.business_type)) AS business_type,
       x.new_channel, x.sub_channel, x.agent_code, x.branch_code, x.is_house_seller, x.is_aggregator_hospital,
       x.h0, x.h1, x.sheet, x.days_from_term_start, x.doa, x.dod, x.y,
       TRY_CAST(c.total_claimed_amount AS DOUBLE)  AS claimed,
       TRY_CAST(e.total_approved_amount AS DOUBLE) AS approved,
       CAST(c.icd_level1 AS STRING) AS icd_level1_raw, CAST(c.icd_block AS STRING) AS icd_block_raw,
       LOWER(TRIM(CAST(h.city AS STRING)))          AS hosp_city,
       h.hospital_name,
       LOWER(TRIM(CAST(m.customer_city AS STRING))) AS member_city,
       f.mem_n_365,
       hv.has_health, hv.ped_first
FROM {CAT}.fwa_g_claim_ctx x
JOIN {CAT}.fwa_g_node_claim c            ON c.id = x.claim_id
LEFT JOIN {CAT}.fwa_g_claim_enrich_v0 e  ON e.claim_no = x.claim_no
LEFT JOIN {CAT}.fwa_g_node_hospital h    ON CAST(h.hospital_code AS STRING) = CAST(x.hospital_code AS STRING)
LEFT JOIN {CAT}.fwa_g_node_member m      ON m.id = concat('Member:', x.member_code)
LEFT JOIN {CAT}.fwa_g_feat_graph_v0 f    ON f.claim_id = x.claim_id
LEFT JOIN hv ON hv.member_key = UPPER(TRIM(CAST(x.member_code AS STRING))) AND hv.policy_id = x.policy_id
WHERE x.t >= DATE'{VIEW_START}' AND x.t <= DATE'{VIEW_END}'
"""
W = spark.sql(FRAME_SQL).toPandas()
n_raw = len(W); W = W.drop_duplicates("claim_id")
print(f"claims in view period {VIEW_START}..{VIEW_END}: {len(W):,} (rows before de-dup {n_raw:,})")
from decimal import Decimal
for c in W.columns:
    if W[c].dtype == object:
        nn = W[c].dropna()
        if len(nn) and isinstance(nn.iloc[0], Decimal):
            W[c] = pd.to_numeric(W[c], errors="coerce").astype(float)
W["t"] = pd.to_datetime(W["t"])
for c in ["doa", "dod", "term_start"]:
    W[c] = pd.to_datetime(W[c], errors="coerce")
W["los"] = (W.dod - W.doa).dt.days
W.loc[W.los < 0, "los"] = np.nan
l1 = W.icd_level1_raw.astype("string").str.upper().str.replace(".", "", regex=False).str.strip().str[:3]
W["icd_l1"] = l1.where(l1.str.match(r"^[A-Z][0-9]{2}$", na=False))
blk = W.icd_block_raw.astype("string").str.upper().str.strip()
W["icd_blk"] = blk.where(blk.str.len() > 0)
for c in ["hosp_city", "member_city"]:
    W[c] = W[c].replace(CITY_ALIASES).where(W[c].astype("string").str.len() > 0)
for c in ["agent_code", "branch_code"]:
    W[c] = W[c].astype("string").str.strip().str.upper().replace("", pd.NA).astype(object).where(lambda v: v.notna(), None)
W["is_house_seller"] = W.is_house_seller.fillna(False).astype(bool)
W["is_aggregator_hospital"] = W.is_aggregator_hospital.fillna(False).astype(bool)
W["seller"] = W.agent_code.where(~W.is_house_seller & W.agent_code.notna())
W["is_nb"] = W.business_type.isin(NEW_BUSINESS)
W["is_nb_port"] = W.business_type.isin(NEW_BUSINESS + PORT_ROLLOVER)
W["early"] = W.days_from_term_start.between(0, EARLY_DAYS)
W["claimed_pos"] = W.claimed.where(W.claimed > 0)
W["out_of_city"] = np.where(W.hosp_city.notna() & W.member_city.notna(), (W.hosp_city != W.member_city).astype(float), np.nan)
W["month6"] = np.where(W.t >= pd.Timestamp(VIEW_END) - pd.DateOffset(months=6), "recent",
                       np.where(W.t >= pd.Timestamp(VIEW_END) - pd.DateOffset(months=12), "previous", "older"))
NUM["view_claims"] = int(len(W))

# COMMAND ----------

# FWA-V-01b | DATA-QUALITY GATE: % of view-period claims with a valid value for each input
paid = W.approved.notna() & (W.approved > 0) & (W.claimed > 0) & (W.approved <= W.claimed)
GATE_ROWS = [
    ("claimed_amount", "final-bill claimed amount > 0", W.claimed.gt(0)),
    ("approved_amount", "approved amount > 0 and <= claimed (paid claims)", paid),
    ("approved_filled_info", "INFO only: approved amount present (zero allowed; rejected claims carry 0)", W.approved.notna()),
    ("dates_los", "admission and discharge dates, discharge >= admission", W.los.notna()),
    ("icd_level1", "ICD level 1, valid 3-character code after cleaning", W.icd_l1.notna()),
    ("icd_block", "ICD block filled", W.icd_blk.notna()),
    ("hospital_city", "hospital city filled", W.hosp_city.notna()),
    ("member_city", "member city filled (current address)", W.member_city.notna()),
    ("business_type", "business type is one of the known values", W.business_type.isin(NEW_BUSINESS + PORT_ROLLOVER + ["RENEWAL BUSINESS"])),
    ("term_start", "policy start found and claim on/after it", W.days_from_term_start.ge(0)),
    ("seller_code", "agent code filled (claims with a policy)", W.agent_code.notna()[W.term_id.notna()]),
    ("branch", "branch code filled (claims with a policy)", W.branch_code.notna()[W.term_id.notna()]),
    ("health_record", "member has a health record for this policy", W.has_health.eq(1)),
    ("member_history", "member's earlier-claims count available", W.mem_n_365.notna()),
]
gate = pd.DataFrame([dict(input=k, rule=r, fill_pct=round(100 * float(s.mean()), 2)) for k, r, s in GATE_ROWS])
gate["passes"] = gate.fill_pct >= FILL_MIN
GATE = dict(zip(gate.input, gate.passes))
DX = "icd_blk" if GATE["icd_block"] else ("icd_l1" if GATE["icd_level1"] else None)
NUM["dx_group"] = DX


def ok(*inputs):
    return all(GATE.get(i, False) for i in inputs)


coverage = pd.DataFrame([
    dict(scope="claims with a non-channel seller (seller views)", pct=round(100 * W.seller.notna().mean(), 2)),
    dict(scope="claims at a platform 'hospital' (left out of hospital flags)", pct=round(100 * W.is_aggregator_hospital.mean(), 2)),
    dict(scope="member city = hospital city (both filled)", pct=round(100 * (1 - W.out_of_city.mean()), 2)),
])
keep("dq_gate", f"Data-quality gate: a lens runs only if all its inputs are >= {FILL_MIN:.0f}% valid", gate,
     f"Diagnosis group used for mix / bill / stay lenses: {DX or 'none (both ICD inputs failed)'}.")
keep("coverage", "Coverage (not a quality test)", coverage, save=False)
print("diagnosis group:", DX)
if W.out_of_city.notna().any() and (1 - W.out_of_city.mean()) < 0.3:
    print(">>> WARNING: member city matches hospital city on < 30% of claims: city names may be spelled differently "
          "in the two sources. Check the top pairs below and extend CITY_ALIASES before trusting the out-of-city lens.")
display(W[W.out_of_city == 1].groupby(["member_city", "hosp_city"]).size().sort_values(ascending=False).head(20)
        .rename("claims").reset_index())

# COMMAND ----------

# FWA-V-02 | HOSPITAL 360 (peers = hospitals in the same city)
H = W[W.hospital_code.notna() & W.hosp_city.notna()].copy()
city_n = H.groupby("hosp_city").size()
hosp = H.groupby("hospital_code").agg(hospital_name=("hospital_name", "first"), city=("hosp_city", "first"),
                                     claims=("claim_id", "size"), platform=("is_aggregator_hospital", "max")).reset_index()


def share_lens(flag_col, ok_mask, name):
    """hospital share of claims with flag vs the same share for its whole city -> adjusted lift."""
    d = H[ok_mask]
    city_rate = d.groupby("hosp_city")[flag_col].mean()
    g = d.groupby("hospital_code").agg(n=(flag_col, "size"), k=(flag_col, "sum"), city=("hosp_city", "first"))
    g[f"{name}_pct"] = (100 * g.k / g.n).round(1)
    g[f"{name}_city_pct"] = (100 * g.city.map(city_rate)).round(1)
    g[f"{name}_lift"] = adj_lift(g.k, g.n, g.city.map(city_rate)).round(2)
    g[f"{name}_red"] = (g[f"{name}_lift"] >= RED_SHARE) & (g.n >= MIN_HOSP_CLAIMS)
    return g[[f"{name}_pct", f"{name}_city_pct", f"{name}_lift", f"{name}_red"]]


lens_parts = []
if ok("business_type"):
    lens_parts.append(share_lens("is_nb", H.business_type.notna(), "new_business"))
if ok("term_start"):
    lens_parts.append(share_lens("early", H.days_from_term_start.ge(0), "early_claim"))
for part in lens_parts:
    hosp = hosp.merge(part, left_on="hospital_code", right_index=True, how="left")

# growth: last 6 months vs previous 6, divided by the city's own growth
gr = H[H.month6 != "older"].groupby(["hospital_code", "month6"]).size().unstack(fill_value=0)
cg = H[H.month6 != "older"].groupby(["hosp_city", "month6"]).size().unstack(fill_value=0)
if {"recent", "previous"} <= set(gr.columns):
    hosp["growth_x"] = hosp.hospital_code.map((gr.recent + 1) / (gr.previous + 1))
    hosp["city_growth_x"] = hosp.city.map((cg.recent + 1) / (cg.previous + 1))
    hosp["growth_vs_city"] = (hosp.growth_x / hosp.city_growth_x).round(2)
    hosp["growth_red"] = (hosp.growth_vs_city >= RED_GROWTH) & hosp.hospital_code.map(gr.previous).fillna(0).ge(MIN_CELL)

# top seller share (information only)
ts = H[H.seller.notna()].groupby(["hospital_code", "seller"]).size()
hosp["top_seller_share_pct"] = hosp.hospital_code.map((100 * ts.groupby(level=0).max() / ts.groupby(level=0).sum()).round(1))

# deduction on paid claims (portfolio view; approved amount is an outcome)
if ok("claimed_amount", "approved_amount"):
    P = H[paid.reindex(H.index, fill_value=False)].copy()
    P["deduction_pct"] = 100 * (1 - P.approved / P.claimed)
    city_med = P.groupby("hosp_city").deduction_pct.median()
    dg = P.groupby("hospital_code").agg(paid_claims=("deduction_pct", "size"), deduction_median_pct=("deduction_pct", "median"))
    hosp = hosp.merge(dg, left_on="hospital_code", right_index=True, how="left")
    hosp["deduction_city_median_pct"] = hosp.city.map(city_med)
    hosp["deduction_gap_pts"] = (hosp.deduction_median_pct - hosp.deduction_city_median_pct).round(1)
    hosp["deduction_red"] = (hosp.deduction_gap_pts >= RED_DEDUCTION_PTS) & hosp.paid_claims.ge(MIN_HOSP_CLAIMS)

# hospital x diagnosis group: mix lift, bill (cost) index, stay index vs the same city
hdx = pd.DataFrame()
if DX:
    D = H[H[DX].notna()]
    cdx = D.groupby(["hosp_city", DX]).agg(city_dx_claims=("claim_id", "size"),
                                         city_dx_bill=("claimed_pos", "median"), city_dx_stay=("los", "median")).reset_index()
    city_total = D.groupby("hosp_city").size().rename("city_claims")
    hdx = D.groupby(["hospital_code", "hosp_city", DX]).agg(claims=("claim_id", "size"), bill_median=("claimed_pos", "median"),
                                                          stay_median=("los", "median")).reset_index()
    hdx = hdx.merge(cdx, on=["hosp_city", DX]).merge(city_total, left_on="hosp_city", right_index=True)
    hdx["hosp_claims"] = hdx.hospital_code.map(D.groupby("hospital_code").size())
    hdx["mix_pct"] = (100 * hdx.claims / hdx.hosp_claims).round(1)
    hdx["city_mix_pct"] = (100 * hdx.city_dx_claims / hdx.city_claims).round(1)
    hdx["mix_lift"] = adj_lift(hdx.claims, hdx.hosp_claims, hdx.city_dx_claims / hdx.city_claims).round(2)
    peer_ok = hdx.city_dx_claims >= MIN_PEER_CELL
    hdx["bill_index"] = np.where(peer_ok & ok("claimed_amount"), hdx.bill_median / hdx.city_dx_bill, np.nan).round(2)
    hdx["stay_index"] = np.where(peer_ok & ok("dates_los") & (hdx.city_dx_stay > 0), hdx.stay_median / hdx.city_dx_stay, np.nan).round(2)
    big = hdx.claims >= MIN_CELL
    hdx["mix_red"] = big & (hdx.mix_lift >= RED_MIX)
    hdx["bill_red"] = big & (hdx.bill_index >= RED_COST)
    hdx["stay_red"] = big & (hdx.stay_index >= RED_STAY)
    hdx = hdx.merge(hosp[["hospital_code", "hospital_name", "platform"]], on="hospital_code", how="left")
    for k_ in ["mix_red", "bill_red", "stay_red"]:
        hosp[k_.replace("_red", "_any_red")] = hosp.hospital_code.isin(hdx.loc[hdx[k_], "hospital_code"])

red_cols = [c for c in hosp.columns if c.endswith("_red")]
hosp["red_lenses"] = hosp[red_cols].fillna(False).astype(bool).sum(axis=1) if red_cols else 0
hosp["red_lens_names"] = hosp[red_cols].fillna(False).astype(bool).apply(
    lambda r: ", ".join(c.replace("_any_red", "").replace("_red", "") for c in red_cols if r[c]), axis=1) if red_cols else ""
hosp["is_red"] = (hosp.red_lenses > 0) & ~hosp.platform.fillna(False).astype(bool)
RED_HOSP = set(hosp.loc[hosp.is_red, "hospital_code"])
NUM["hospitals"] = dict(hospitals=int(len(hosp)), red=int(hosp.is_red.sum()),
                        red_claim_share_pct=round(100 * float(W.hospital_code.isin(RED_HOSP).mean()), 2),
                        by_lens={c: int(hosp[c].fillna(False).astype(bool).sum()) for c in red_cols})
print("hospital 360:", NUM["hospitals"])
keep("hospital", "Hospital 360: every hospital vs hospitals in the same city",
     hosp.sort_values(["red_lenses", "claims"], ascending=False),
     f"Red = at least one lens past its threshold (shares: adjusted lift >= {RED_SHARE}; mix >= {RED_MIX}; "
     f"bill or stay >= {RED_COST}x city median; growth >= {RED_GROWTH}x city; deduction >= {RED_DEDUCTION_PTS:.0f} pts above city). "
     "Platform codes are listed but never marked red.")
if len(hdx):
    keep("hospital_dx", "Hospital x diagnosis group: too many, too expensive, too long?",
         hdx[hdx.mix_red | hdx.bill_red | hdx.stay_red].sort_values("claims", ascending=False),
         f"Cells with >= {MIN_CELL} claims; city medians need >= {MIN_PEER_CELL} claims.")

# COMMAND ----------

# FWA-V-03 | SELLER 360 (peers = same branch AND same sub-channel; channel / house codes excluded)
# (a) first-year claim rate: of the new-business policies a seller sold, share with a claim within 365 days of start
FYR_SQL = f"""
WITH tc AS (
    SELECT term_id, agent_code, branch_code, MIN(DATEDIFF(t, term_start)) AS first_gap
    FROM {CAT}.fwa_g_claim_ctx
    WHERE term_id IS NOT NULL AND UPPER(TRIM(business_type)) IN ({NB_SQL})
      AND term_start >= DATE'{COHORT_START}' AND term_start <= DATE'{COHORT_END}'
      AND DATEDIFF(t, term_start) >= 0
    GROUP BY 1, 2, 3
)
SELECT UPPER(TRIM(CAST(agent_code AS STRING))) AS seller, NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '') AS branch_code,
       COUNT_IF(first_gap < 365) AS policies_claimed_1y
FROM tc GROUP BY 1, 2
"""
EXP_SQL = f"""
SELECT UPPER(TRIM(CAST(seller_code AS STRING))) AS seller, NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '') AS branch_code,
       sub_channel, SUM(n_policy_terms_issued) AS policies_sold
FROM {CAT}.fwa_g_seller_exposure
WHERE UPPER(TRIM(business_type)) IN ({NB_SQL})
  AND TRY_CAST(issue_month AS DATE) >= DATE'{COHORT_START}' AND TRY_CAST(issue_month AS DATE) <= DATE'{COHORT_END}'
GROUP BY 1, 2, 3
"""
house = set(W.loc[W.is_house_seller, "agent_code"].dropna())
fy_num = spark.sql(FYR_SQL).toPandas()
expo = spark.sql(EXP_SQL).toPandas()
for c in ["policies_claimed_1y", "policies_sold"]:
    for f_ in (fy_num, expo):
        if c in f_:
            f_[c] = pd.to_numeric(f_[c], errors="coerce").fillna(0)

# each seller's home branch and sub-channel = where most of their new policies were sold
home = expo.sort_values("policies_sold", ascending=False).drop_duplicates("seller")[["seller", "branch_code", "sub_channel"]]
sel = expo.groupby("seller").policies_sold.sum().rename("policies_sold").reset_index().merge(home, on="seller", how="left")
sel = sel.merge(fy_num.groupby("seller").policies_claimed_1y.sum().reset_index(), on="seller", how="left").fillna({"policies_claimed_1y": 0})
sel = sel[~sel.seller.isin(house)]
for peer in ["branch_code", "sub_channel"]:
    pr = sel.groupby(peer).policies_claimed_1y.sum() / sel.groupby(peer).policies_sold.sum()
    sel[f"fyr_{peer}_pct"] = (100 * sel[peer].map(pr)).round(2)
    sel[f"fyr_lift_vs_{peer}"] = adj_lift(sel.policies_claimed_1y, sel.policies_sold, sel[peer].map(pr)).round(2)
sel["first_year_claim_rate_pct"] = (100 * sel.policies_claimed_1y / sel.policies_sold.where(sel.policies_sold > 0)).round(2)
sel["fyr_red"] = (sel.policies_sold >= MIN_SELLER_POLICIES) & (sel.fyr_lift_vs_branch_code >= RED_SHARE) \
                 & (sel.fyr_lift_vs_sub_channel >= RED_SHARE) if ok("term_start", "business_type") else False

# (b) claim-based lenses on view-period claims: early claims, out-of-city treatment
S = W[W.seller.notna()].copy()
s_home = S.groupby("seller").agg(view_claims=("claim_id", "size"))
for col, name, needs in [("early", "early_claim", ("term_start",)), ("out_of_city", "out_of_city", ("hospital_city", "member_city"))]:
    if not ok(*needs):
        continue
    d = S[S[col].notna()]
    g = d.groupby("seller").agg(n=(col, "size"), k=(col, "sum"))
    g = g.join(sel.set_index("seller")[["branch_code", "sub_channel"]], how="left")
    g[f"{name}_pct"] = (100 * g.k / g.n).round(1)
    reds = []
    for peer in ["branch_code", "sub_channel"]:
        pr = d.assign(peer=d.seller.map(g[peer])).groupby("peer")[col].mean()
        g[f"{name}_lift_vs_{peer}"] = adj_lift(g.k, g.n, g[peer].map(pr)).round(2)
        reds.append(g[f"{name}_lift_vs_{peer}"] >= RED_SHARE)
    g[f"{name}_red"] = (g.n >= MIN_HOSP_CLAIMS) & reds[0] & reds[1]
    s_home = s_home.join(g[[f"{name}_pct", f"{name}_lift_vs_branch_code", f"{name}_lift_vs_sub_channel", f"{name}_red"]], how="left")

# (c) seller -> hospital funnelling, inside the hospital's city
pairs = pd.DataFrame()
if ok("hospital_city", "seller_code"):
    F = W[W.seller.notna() & W.hosp_city.notna() & ~W.is_aggregator_hospital]
    city_claims = W[W.hosp_city.notna()].groupby("hosp_city").size()
    hosp_city_claims = W[W.hosp_city.notna()].groupby(["hosp_city", "hospital_code"]).size()
    sc = F.groupby(["seller", "hosp_city"]).size().rename("seller_city_claims")
    pairs = F.groupby(["seller", "hosp_city", "hospital_code"]).size().rename("pair_claims").reset_index()
    pairs = pairs.join(sc, on=["seller", "hosp_city"])
    pairs["hospital_city_share_pct"] = (100 * pairs.set_index(["hosp_city", "hospital_code"]).index.map(hosp_city_claims).values
                                        / pairs.hosp_city.map(city_claims).values).round(2)
    pairs["seller_share_pct"] = (100 * pairs.pair_claims / pairs.seller_city_claims).round(1)
    pairs["expected"] = pairs.seller_city_claims * pairs.hospital_city_share_pct / 100
    pairs["funnel_lift"] = ((pairs.pair_claims + 1) / (pairs.expected + 1)).round(2)
    elig = (pairs.seller_city_claims >= FUNNEL_MIN_CITY) & (pairs.pair_claims >= FUNNEL_MIN_PAIR)
    cut = np.percentile(pairs.loc[elig, "funnel_lift"], 100 - FUNNEL_TOP_PCT) if elig.any() else np.inf
    pairs["funnel_top"] = elig & (pairs.funnel_lift >= cut)
    pairs["hospital_name"] = pairs.hospital_code.map(hosp.set_index("hospital_code").hospital_name)
    NUM["funnel"] = dict(eligible_pairs=int(elig.sum()), cut_off_lift=round(float(cut), 2) if np.isfinite(cut) else None,
                         top_pairs=int(pairs.funnel_top.sum()),
                         lift_percentiles={str(q): round(float(np.percentile(pairs.loc[elig, "funnel_lift"], q)), 2)
                                           for q in (50, 90, 95, 99)} if elig.any() else {})
    print("funnelling:", NUM["funnel"])
    s_home = s_home.join(pairs[pairs.funnel_top].groupby("seller").size().rename("funnel_top_pairs"), how="left")
    s_home["funnel_red"] = s_home.funnel_top_pairs.fillna(0) > 0
FUNNEL_TOP = set(map(tuple, pairs.loc[pairs.funnel_top, ["seller", "hospital_code"]].values)) if len(pairs) else set()

seller = sel.set_index("seller").join(s_home, how="outer").reset_index().rename(columns={"index": "seller"})
s_red = [c for c in seller.columns if c.endswith("_red")]
seller[s_red] = seller[s_red].fillna(False).astype(bool)
seller["red_lenses"] = seller[s_red].fillna(False).astype(bool).sum(axis=1)
seller["is_red"] = seller.red_lenses > 0
RED_SELLER = set(seller.loc[seller.is_red, "seller"])
NUM["sellers"] = dict(sellers=int(len(seller)), red=int(seller.is_red.sum()),
                      by_lens={c: int(seller[c].fillna(False).astype(bool).sum()) for c in s_red})
print("seller 360:", NUM["sellers"])
keep("seller", "Seller 360: each seller vs the same branch and the same sub-channel",
     seller.sort_values(["red_lenses", "policies_sold"], ascending=False),
     f"Red = high against BOTH peer groups (adjusted lift >= {RED_SHARE}), or a top-{FUNNEL_TOP_PCT:g}% funnelling pair. "
     f"First-year claim rate = new-business policies sold {COHORT_START}..{COHORT_END} with a cashless claim within 365 days.")
if len(pairs):
    keep("seller_pairs", f"Seller -> hospital funnelling: top {FUNNEL_TOP_PCT:g}% of pairs (same city)",
         pairs[pairs.funnel_top].sort_values("funnel_lift", ascending=False),
         f"Pairs need >= {FUNNEL_MIN_CITY} seller claims in the city and >= {FUNNEL_MIN_PAIR} at the hospital. "
         "Lift = (pair claims + 1) / (seller's city claims x hospital's city share + 1).")

# COMMAND ----------

# FWA-V-04 | MANAGER ROLL-UP (first manager above the front-line seller, h1). Hierarchy = today's mapping.
M = W[W.h1.notna()]
mgr_of = M[M.seller.notna()].groupby(["seller", "h1"]).size().reset_index(name="n") \
         .sort_values("n", ascending=False).drop_duplicates("seller").set_index("seller").h1
team = seller.assign(h1=seller.seller.map(mgr_of)).dropna(subset=["h1"])
mgr = team.groupby("h1").agg(sellers=("seller", "size"), red_sellers=("is_red", "sum"),
                             policies_sold=("policies_sold", "sum"), policies_claimed_1y=("policies_claimed_1y", "sum")).reset_index()
mgr["sheet"] = mgr.h1.map(M.groupby("h1").sheet.first())
mgr["red_seller_pct"] = (100 * mgr.red_sellers / mgr.sellers).round(1)
sheet_red = team.assign(sheet=team.h1.map(M.groupby("h1").sheet.first())).groupby("sheet").is_red.mean()
mgr["sheet_red_seller_pct"] = (100 * mgr.sheet.map(sheet_red)).round(1)
mgr["red_seller_lift"] = adj_lift(mgr.red_sellers, mgr.sellers, mgr.sheet.map(sheet_red)).round(2)
mgr["first_year_claim_rate_pct"] = (100 * mgr.policies_claimed_1y / mgr.policies_sold.where(mgr.policies_sold > 0)).round(2)
sheet_fyr = mgr.groupby("sheet").policies_claimed_1y.sum() / mgr.groupby("sheet").policies_sold.sum()
mgr["fyr_lift_vs_sheet"] = adj_lift(mgr.policies_claimed_1y, mgr.policies_sold, mgr.sheet.map(sheet_fyr)).round(2)
for col, name in [("early", "early_claim"), ("out_of_city", "out_of_city")]:
    d = M[M[col].notna()]
    rate = d.groupby("sheet")[col].mean()
    g = d.groupby("h1").agg(n=(col, "size"), k=(col, "sum"), sheet=("sheet", "first"))
    mgr[f"{name}_pct"] = mgr.h1.map((100 * g.k / g.n).round(1))
    mgr[f"{name}_lift_vs_sheet"] = mgr.h1.map(adj_lift(g.k, g.n, g.sheet.map(rate)).round(2))
mgr["role"] = mgr.h1.str.split(":").str[0]
mgr["code"] = mgr.h1.str.split(":").str[1]
mgr["is_red"] = (mgr.sellers >= 5) & ((mgr.red_seller_lift >= RED_SHARE) | (mgr.fyr_lift_vs_sheet >= RED_SHARE)
                                       | (mgr.get("early_claim_lift_vs_sheet", 0) >= RED_SHARE))
NUM["managers"] = dict(managers=int(len(mgr)), red=int(mgr.is_red.sum()))
print("manager roll-up:", NUM["managers"])
keep("manager", "Manager roll-up: teams vs the same channel sheet",
     mgr.drop(columns=["h1"]).sort_values(["is_red", "red_seller_lift"], ascending=False),
     f"Red = team of >= 5 sellers with adjusted lift >= {RED_SHARE} vs its channel sheet on red-seller share, "
     "first-year claim rate or early claims. Today's hierarchy applied to all policies.")

# COMMAND ----------

# FWA-V-05 | BRANCH 360 (peers = branches of the same sub-channel)
B = W[W.branch_code.notna()].copy()
b_sub = B.groupby("branch_code").sub_channel.agg(lambda s: s.value_counts().index[0] if s.notna().any() else None)
B["peer"] = B.branch_code.map(b_sub)
B["at_red_hospital"] = B.hospital_code.isin(RED_HOSP).astype(float)
br = B.groupby("branch_code").agg(claims=("claim_id", "size")).reset_index()
br["sub_channel"] = br.branch_code.map(b_sub)
try:
    bn = spark.table(f"{CAT}.fwa_g_node_branch").select("branch_code", "branch_name").toPandas()
    br["branch_name"] = br.branch_code.map(dict(zip(bn.branch_code.astype(str).str.strip().str.upper(), bn.branch_name)))
except Exception:
    br["branch_name"] = None
b_red = []
for col, name, needs in [("early", "early_claim", ("term_start",)), ("out_of_city", "out_of_city", ("hospital_city", "member_city")),
                         ("at_red_hospital", "red_hospital", ())]:
    if not ok(*needs):
        continue
    d = B[B[col].notna()]
    rate = d.groupby("peer")[col].mean()
    g = d.groupby("branch_code").agg(n=(col, "size"), k=(col, "sum"))
    br[f"{name}_pct"] = br.branch_code.map((100 * g.k / g.n).round(1))
    br[f"{name}_peer_pct"] = (100 * br.sub_channel.map(rate)).round(1)
    br[f"{name}_lift"] = br.branch_code.map(adj_lift(g.k, g.n, g.index.map(b_sub).map(rate)).round(2))
    br[f"{name}_red"] = (br[f"{name}_lift"] >= RED_SHARE) & (br.claims >= MIN_HOSP_CLAIMS)
    b_red.append(f"{name}_red")
# first-year claim rate per branch: all sellers, house codes included (branch view)
bfy = fy_num.groupby("branch_code").policies_claimed_1y.sum()
bex = expo.groupby("branch_code").policies_sold.sum()
br["policies_sold"] = br.branch_code.map(bex)
br["policies_claimed_1y"] = br.branch_code.map(bfy).fillna(0)
br["first_year_claim_rate_pct"] = (100 * br.policies_claimed_1y / br.policies_sold.where(br.policies_sold > 0)).round(2)
sub_fyr = br.groupby("sub_channel").policies_claimed_1y.sum() / br.groupby("sub_channel").policies_sold.sum()
br["fyr_lift"] = adj_lift(br.policies_claimed_1y, br.policies_sold.fillna(0), br.sub_channel.map(sub_fyr)).round(2)
if ok("term_start", "business_type"):
    br["fyr_red"] = (br.fyr_lift >= RED_SHARE) & (br.policies_sold.fillna(0) >= MIN_SELLER_POLICIES)
    b_red.append("fyr_red")
# branch x diagnosis group: mix and bill vs the same sub-channel
bdx = pd.DataFrame()
if DX:
    D = B[B[DX].notna()]
    pdx = D.groupby(["peer", DX]).agg(peer_dx_claims=("claim_id", "size"), peer_dx_bill=("claimed_pos", "median")).reset_index()
    ptot = D.groupby("peer").size().rename("peer_claims")
    bdx = D.groupby(["branch_code", "peer", DX]).agg(claims=("claim_id", "size"), bill_median=("claimed_pos", "median")).reset_index()
    bdx = bdx.merge(pdx, on=["peer", DX]).merge(ptot, left_on="peer", right_index=True)
    bdx["branch_claims"] = bdx.branch_code.map(D.groupby("branch_code").size())
    bdx["mix_pct"] = (100 * bdx.claims / bdx.branch_claims).round(1)
    bdx["peer_mix_pct"] = (100 * bdx.peer_dx_claims / bdx.peer_claims).round(1)
    bdx["mix_lift"] = adj_lift(bdx.claims, bdx.branch_claims, bdx.peer_dx_claims / bdx.peer_claims).round(2)
    bdx["bill_index"] = np.where((bdx.peer_dx_claims >= MIN_PEER_CELL) & ok("claimed_amount"),
                                 bdx.bill_median / bdx.peer_dx_bill, np.nan).round(2)
    bdx["mix_red"] = (bdx.claims >= MIN_CELL) & (bdx.mix_lift >= RED_MIX)
    bdx["bill_red"] = (bdx.claims >= MIN_CELL) & (bdx.bill_index >= RED_COST)
    br["dx_mix_red"] = br.branch_code.isin(bdx.loc[bdx.mix_red, "branch_code"])
    br["dx_bill_red"] = br.branch_code.isin(bdx.loc[bdx.bill_red, "branch_code"])
    b_red += ["dx_mix_red", "dx_bill_red"]
br["red_lenses"] = br[b_red].fillna(False).astype(bool).sum(axis=1) if b_red else 0
br["is_red"] = br.red_lenses > 0
RED_BRANCH = set(br.loc[br.is_red, "branch_code"])
top_h = B.groupby(["branch_code", "hospital_name"]).size().rename("n").reset_index().sort_values("n", ascending=False) \
         .groupby("branch_code").head(3).groupby("branch_code").hospital_name.agg(lambda s: "; ".join(map(str, s)))
br["top_3_hospitals"] = br.branch_code.map(top_h)
NUM["branches"] = dict(branches=int(len(br)), red=int(br.is_red.sum()),
                       by_lens={c: int(br[c].fillna(False).astype(bool).sum()) for c in b_red})
print("branch 360:", NUM["branches"])
keep("branch", "Branch 360: each branch vs branches of the same sub-channel",
     br.sort_values(["red_lenses", "claims"], ascending=False),
     f"Red = adjusted lift >= {RED_SHARE} on a share, or a diagnosis cell with mix >= {RED_MIX} or bill >= {RED_COST}x peers.")
if len(bdx):
    keep("branch_dx", "Branch x diagnosis group: unusual case mix or bills vs the same sub-channel",
         bdx[bdx.mix_red | bdx.bill_red].sort_values("claims", ascending=False))

# COMMAND ----------

# FWA-V-06 | CLAIM 360: nine yes/no review signals -> signal score (a signal runs only if its inputs passed the gate)
C = W.copy()
SIG = {}
if ok("term_start", "business_type"):
    SIG["S1 early claim on a new / port policy"] = C.is_nb_port & C.early
if DX and ok("claimed_amount", "hospital_city"):
    cm = C[C[DX].notna()].groupby(["hosp_city", DX]).claimed_pos.agg(["median", "size"])
    med = C.set_index(["hosp_city", DX]).index.map(cm["median"].where(cm["size"] >= MIN_PEER_CELL))
    SIG["S2 bill >= 1.5x city median for its diagnosis"] = pd.Series(C.claimed_pos.values >= SIG_BILL_X * np.asarray(med, float), index=C.index)
if DX and ok("dates_los", "hospital_city"):
    sm = C[C[DX].notna()].groupby(["hosp_city", DX]).los.agg(["median", "size"])
    smed = np.asarray(C.set_index(["hosp_city", DX]).index.map(sm["median"].where(sm["size"] >= MIN_PEER_CELL)), float)
    SIG["S3 stay far longer than usual for its diagnosis"] = pd.Series(
        (C.los.values >= SIG_STAY_X * smed) & (C.los.values >= smed + SIG_STAY_EXTRA), index=C.index)
if SAME_STAY_ON:
    pass   # S4 on hold: same member + hospital + admission date (needs the child-claim check first)
if len(RED_HOSP):
    SIG["S5 hospital has a red lens"] = C.hospital_code.isin(RED_HOSP)
if FUNNEL_TOP:
    SIG["S6 seller -> hospital funnelling pair"] = pd.Series([(s, h) in FUNNEL_TOP for s, h in zip(C.seller, C.hospital_code)], index=C.index)
if ok("member_history"):
    SIG["S7 member had 3+ claims in the year before"] = C.mem_n_365.fillna(0) >= SIG_MEMBER_CLAIMS_365
if ok("hospital_city", "member_city"):
    SIG["S8 treated outside the member's city"] = C.out_of_city == 1
if ok("icd_level1", "term_start", "health_record"):
    SIG["S9 chronic diagnosis soon after start, none declared"] = (
        C.icd_l1.isin(CHRONIC_CODES) & C.days_from_term_start.between(0, EARLY_DAYS) & C.has_health.eq(1) & C.ped_first.isna())
for k, v in SIG.items():
    C[k] = v.fillna(False).astype(bool)
C["signal_score"] = C[list(SIG)].sum(axis=1) if SIG else 0
months = max(C.t_month.nunique(), 1)
sig_tab = pd.DataFrame([dict(signal=k, claims=int(C[k].sum()), pct_of_claims=round(100 * C[k].mean(), 2),
                             per_month=round(C[k].sum() / months)) for k in SIG])
score_tab = C.signal_score.clip(upper=4).value_counts().sort_index().rename_axis("signal_score").reset_index(name="claims")
score_tab["signal_score"] = score_tab.signal_score.map(lambda v: f"{v}+" if v == 4 else str(v))
score_tab["pct"] = (100 * score_tab.claims / len(C)).round(2)
NUM["signals"] = sig_tab.to_dict("records"); NUM["signal_score"] = score_tab.to_dict("records")
keep("claim_signals_summary", "Claim 360: how many claims each signal flags", sig_tab,
     f"View period {VIEW_START}..{VIEW_END} ({months} months). Same-stay signal on hold.")
keep("claim_score_summary", "Signal score: how many signals each claim trips", score_tab)
# claim-level table stays internal (claim numbers): fwa_g_360_claim_signals_internal
internal = C[["claim_id", "claim_no", "t_month", "hospital_code", "seller", "branch_code", "h1", "signal_score"] + list(SIG)]
try:
    spark.createDataFrame(_spark_safe(internal)).write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{CAT}.fwa_g_360_claim_signals_internal")
except Exception as e:
    print("note: internal claim table not saved ->", str(e)[:160])

# COMMAND ----------

# FWA-V-07 | DISCREPANCY CHECK (labels used only here): flagged vs rest, view period
C["reviewed"] = C.y.notna()
C["discrepant"] = C.y.eq(1)
tot_claims, tot_disc = len(C), int(C.discrepant.sum())


def row(view, group, mask):
    d = C[mask]
    rv = int(d.reviewed.sum())
    return dict(view=view, group=group, claims=len(d), pct_reviewed=round(100 * rv / max(len(d), 1), 1),
                reviewed=rv, discrepant=int(d.discrepant.sum()),
                pct_discrepant_of_reviewed=round(100 * d.discrepant.sum() / rv, 1) if rv else None,
                share_of_claims_pct=round(100 * len(d) / tot_claims, 2),
                share_of_discrepant_pct=round(100 * d.discrepant.sum() / max(tot_disc, 1), 2))


rows = [row("All claims", "all", C.index == C.index)]
nonplat = ~C.is_aggregator_hospital
rows += [row("Hospital 360", "red hospitals", nonplat & C.hospital_code.isin(RED_HOSP)),
         row("Hospital 360", "other hospitals", nonplat & ~C.hospital_code.isin(RED_HOSP))]
rows += [row("Seller 360", "red sellers", C.seller.isin(RED_SELLER)),
         row("Seller 360", "other sellers", C.seller.notna() & ~C.seller.isin(RED_SELLER))]
if FUNNEL_TOP:
    fz = C["S6 seller -> hospital funnelling pair"] if "S6 seller -> hospital funnelling pair" in C else pd.Series(False, index=C.index)
    rows += [row("Funnelling", f"top {FUNNEL_TOP_PCT:g}% pairs", fz),
             row("Funnelling", "all other seller claims", C.seller.notna() & ~fz)]
rows += [row("Manager roll-up", "teams of red managers", C.h1.isin(set(mgr.loc[mgr.is_red, "h1"]))),
         row("Manager roll-up", "other teams", C.h1.notna() & ~C.h1.isin(set(mgr.loc[mgr.is_red, "h1"])))]
rows += [row("Branch 360", "red branches", C.branch_code.isin(RED_BRANCH)),
         row("Branch 360", "other branches", C.branch_code.notna() & ~C.branch_code.isin(RED_BRANCH))]
for s in ["0", "1", "2", "3", "4+"]:
    rows.append(row("Signal score", f"score {s}", C.signal_score.clip(upper=4).astype(str).replace("4", "4+") == s))
for k in SIG:
    rows.append(row("Single signal", k, C[k]))
disc = pd.DataFrame(rows)
NUM["discrepancy_check"] = disc.to_dict("records")
keep("discrepancy_check", "Discrepancy check: how reviewed claims fall in the flagged groups", disc,
     "Lenses were built without labels. % reviewed shows where reviewers already looked: if flagged groups were reviewed "
     "much more, part of any difference is reviewer attention, not behaviour. Review signals, not proof of fraud.")

# COMMAND ----------

# FWA-V-08a | charts
if len(sig_tab):
    fig, ax = plt.subplots(figsize=(9, 0.45 * len(sig_tab) + 1.2))
    s2 = sig_tab.sort_values("pct_of_claims"); yy = np.arange(len(s2))
    ax.barh(yy, s2.pct_of_claims, height=0.55, color=BLUE)
    for yv, p, n in zip(yy, s2.pct_of_claims, s2.per_month):
        ax.text(p + 0.1, yv, f"{p:.1f}%  (~{n:,}/month)", va="center", fontsize=9)
    ax.set_yticks(yy); ax.set_yticklabels(s2.signal, fontsize=9); ax.set_xlabel("% of claims in the view period")
    ax.set_xlim(0, s2.pct_of_claims.max() * 1.35 + 0.5)
    save_fig(fig, "v06_signals", "How many claims each review signal flags", f"{VIEW_START} to {VIEW_END}.")

pairs_view = disc[disc.view.isin(["Hospital 360", "Seller 360", "Funnelling", "Manager roll-up", "Branch 360"])]
if len(pairs_view):
    views = list(dict.fromkeys(pairs_view.view))
    fig, ax = plt.subplots(figsize=(9, 0.8 * len(views) + 1.2))
    yy = np.arange(len(views))[::-1]
    flag = [pairs_view[pairs_view.view == v].iloc[0] for v in views]
    rest = [pairs_view[pairs_view.view == v].iloc[1] for v in views]
    ax.barh(yy + 0.2, [r.pct_discrepant_of_reviewed or 0 for r in flag], height=0.36, color=BLUE, label="flagged group")
    ax.barh(yy - 0.2, [r.pct_discrepant_of_reviewed or 0 for r in rest], height=0.36, color=GRAY, label="everyone else")
    for yv, r in zip(yy, flag):
        ax.text((r.pct_discrepant_of_reviewed or 0) + 0.5, yv + 0.2, f"{r.pct_discrepant_of_reviewed}%  ({r.pct_reviewed}% reviewed)", va="center", fontsize=9)
    for yv, r in zip(yy, rest):
        ax.text((r.pct_discrepant_of_reviewed or 0) + 0.5, yv - 0.2, f"{r.pct_discrepant_of_reviewed}%  ({r.pct_reviewed}% reviewed)", va="center", fontsize=9, color=INK2)
    ax.set_yticks(yy); ax.set_yticklabels(views); ax.set_xlabel("% of reviewed claims found discrepant"); ax.set_xlim(0, 100)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    save_fig(fig, "v07_discrepancy_check", "Reviewed claims in flagged groups vs everyone else", "Same view period for both bars.")

if len(hdx) and hdx.bill_red.any():
    top = hdx[hdx.bill_red & ~hdx.platform.fillna(False).astype(bool)].sort_values("bill_index", ascending=False).head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(top) + 1.2)); yy = np.arange(len(top))
    ax.barh(yy, top.bill_index - 1, left=1, height=0.55, color=ORANGE)
    for yv, v, n in zip(yy, top.bill_index, top.claims):
        ax.text(v + 0.03, yv, f"{v:.2f}x  (n={n})", va="center", fontsize=9)
    ax.axvline(1, color=GRAY, ls="--", lw=1)
    ax.set_yticks(yy); ax.set_yticklabels([f"{str(h)[:28]} ({c}) · {d}" for h, c, d in zip(top.hospital_name, top.hosp_city, top[DX])], fontsize=8.5)
    ax.set_xlabel("median bill vs same-city hospitals, same diagnosis group")
    save_fig(fig, "v02_hospital_bills", "Hospitals billing far above their city for the same diagnosis", f"Cells with >= {MIN_CELL} claims.")

if "fyr_lift" in br and br.fyr_lift.notna().any():
    top = br[br.policies_sold.fillna(0) >= MIN_SELLER_POLICIES].sort_values("fyr_lift", ascending=False).head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(top) + 1.2)); yy = np.arange(len(top))
    ax.barh(yy, top.fyr_lift - 1, left=1, height=0.55, color=BLUE)
    for yv, v, r in zip(yy, top.fyr_lift, top.first_year_claim_rate_pct):
        ax.text(v + 0.03, yv, f"{v:.2f}x  ({r}% of new policies claimed in year 1)", va="center", fontsize=9)
    ax.axvline(1, color=GRAY, ls="--", lw=1)
    ax.set_yticks(yy); ax.set_yticklabels([f"{b} {str(n)[:24] if n else ''}" for b, n in zip(top.branch_code, top.branch_name)], fontsize=8.5)
    ax.set_xlabel("first-year claim rate vs branches of the same sub-channel (adjusted lift)")
    save_fig(fig, "v05_branch_first_year", "Branches whose new policies turn into claims fastest", f"Policies sold {COHORT_START} to {COHORT_END}.")

# COMMAND ----------

# FWA-V-08b | HTML report + numbers JSON, then copy to the volume
def html_table(frame, n=25):
    return frame.head(n).to_html(index=False, border=0, classes="t", na_rep="",
                                 float_format=lambda v: f"{v:,.2f}" if abs(v) < 100 else f"{v:,.0f}")


fig_by = {f["key"]: f for f in FIGS}
ORDER = [("dq_gate", None, "0 · Data quality: which lenses could run"),
         ("hospital", "v02_hospital_bills", "1 · Hospital 360"), ("hospital_dx", None, "1b · Hospital x diagnosis group"),
         ("seller", None, "2 · Seller 360"), ("seller_pairs", None, "2b · Seller -> hospital funnelling"),
         ("manager", None, "3 · Manager roll-up"), ("branch", "v05_branch_first_year", "4 · Branch 360"),
         ("branch_dx", None, "4b · Branch x diagnosis group"),
         ("claim_signals_summary", "v06_signals", "5 · Claim 360: review signals"), ("claim_score_summary", None, "5b · Signal score"),
         ("discrepancy_check", "v07_discrepancy_check", "6 · How reviewed claims fall in the flagged groups")]
sections = []
for tk, fk, head in ORDER:
    if tk not in TABLES and fk not in fig_by:
        continue
    parts = [f"<h2>{head}</h2>"]
    if fk in fig_by:
        f = fig_by[fk]; parts.append(f"<p class='cap'><b>{f['title']}.</b> {f['caption']}</p><img src='data:image/png;base64,{f['b64']}'/>")
    if tk in TABLES:
        t = TABLES[tk]
        if t["caption"]:
            parts.append(f"<p class='cap'>{t['caption']}</p>")
        parts.append(html_table(t["df"]))
    sections.append("<section>" + "".join(parts) + "</section>")
CSS = ("body{font-family:Segoe UI,Arial,sans-serif;color:#191919;max-width:1150px;margin:24px auto;padding:0 16px;line-height:1.45}"
       "h1{font-size:22px} h2{font-size:17px;margin-top:28px;border-bottom:1px solid #e5e5e5;padding-bottom:4px}"
       ".cap{color:#666;font-size:13px} img{max-width:100%} table.t{border-collapse:collapse;font-size:11.5px}"
       ".t th{background:#f4f4f4;text-align:left} .t th,.t td{padding:3px 7px;border-bottom:1px solid #eee}"
       ".note{background:#f7f7f7;border-left:3px solid #9c9c9c;padding:8px 12px;font-size:13px}")
note = (f"<div class='note'><b>How to read:</b> every number compares an entity with fair peers (same city, branch or sub-channel). "
        f"Lift 1.0 = like its peers; adjusted lift guards against small counts. Claims {VIEW_START} to {VIEW_END}. "
        f"Labels appear only in section 6. Hierarchy = today's mapping. City = member's current address. "
        f"These are review signals, not findings of fraud. Built {dt.date.today()}.</div>")
html = (f"<!doctype html><html><head><meta charset='utf-8'><title>FWA 360 views</title><style>{CSS}</style></head><body>"
        f"<h1>FWA 360 views: hospital, seller, branch, claim</h1>{note}{''.join(sections)}</body></html>")
html_path = os.path.join(OUT_DIR, f"fwa_360_views_{dt.date.today():%Y%m%d}.html")
open(html_path, "w", encoding="utf-8").write(html)


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if o != o else round(float(o), 4)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


json.dump(_clean(NUM), open(os.path.join(OUT_DIR, "views_360_numbers.json"), "w"), indent=2, default=str)
print("written:", sorted(os.listdir(OUT_DIR)))
try:
    displayHTML(html)
except Exception:
    pass

if not VOL_DIR.strip():
    print(">>> Add the path: set VOL_DIR in cell V-00 (e.g. /Volumes/<catalog>/<schema>/<volume>/views_360), run V-00, then re-run this cell.")
elif not VOL_DIR.startswith("/Volumes/"):
    print(f">>> VOL_DIR must start with /Volumes/ (got '{VOL_DIR}'). Fix it in V-00 and re-run this cell.")
else:
    dbutils.fs.cp(f"file:{OUT_DIR}", VOL_DIR, recurse=True)
    print("copied", OUT_DIR, "->", VOL_DIR)
    display(dbutils.fs.ls(VOL_DIR))

# COMMAND ----------

# FWA-V-09 | hand-back block (aggregates only: no claim numbers, member codes or person names)
def md(frame, n=30):
    f = frame.head(n)
    out = ["| " + " | ".join(map(str, f.columns)) + " |", "|" + "---|" * len(f.columns)]
    for r in f.itertuples(index=False):
        out.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in r) + " |")
    return "\n".join(out)


print("## numbers\n```json\n" + json.dumps(_clean(NUM), indent=1, default=str)[:15000] + "\n```")
for k in ["dq_gate", "claim_signals_summary", "claim_score_summary", "discrepancy_check"]:
    if k in TABLES:
        print(f"\n### {TABLES[k]['title']}\n" + md(TABLES[k]["df"], 40))
if "hospital" in TABLES:
    cols = [c for c in ["hospital_code", "hospital_name", "city", "claims", "red_lens_names"] if c in hosp]
    print("\n### Top 20 red hospitals\n" + md(hosp[hosp.is_red].sort_values("claims", ascending=False)[cols], 20))
if "branch" in TABLES:
    cols = [c for c in ["branch_code", "branch_name", "sub_channel", "claims", "red_lenses", "fyr_lift", "early_claim_lift", "out_of_city_lift"] if c in br]
    print("\n### Top 15 red branches\n" + md(br[br.is_red].sort_values("claims", ascending=False)[cols], 15))
if len(pairs):
    print("\n### Top 15 funnelling pairs (codes + hospital names)\n" +
          md(pairs[pairs.funnel_top].sort_values("funnel_lift", ascending=False)[["seller", "hospital_name", "hosp_city", "pair_claims", "seller_city_claims", "seller_share_pct", "hospital_city_share_pct", "funnel_lift"]], 15))
