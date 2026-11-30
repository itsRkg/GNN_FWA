"""Raw source tables -> processed tables for the graph builder and the insights.

    python -m src.clean.pipeline        (writes data/processed/*.csv)

Input folder comes from settings: `source: synthetic` reads data/synthetic; later `source: real` reads data/real
(after renaming real columns with config/column_map.yaml, A5). Nothing here reads _planted_truth.json.
"""
import pandas as pd

from src.clean.claim_id import parse_claim_id
from src.clean.hospital import assign_hospital_keys
from src.clean.icd import check_icd_format
from src.clean.text import normalise_name
from src.common import load_settings, load_yaml, path_for

DATE_COLS_CLAIM = ["claim_intimation_date", "doa", "dod", "repudiation_date", "denial_date",
                   "lastaction_date", "finalclosuredate_date"]
INDICATORS = ["ped_flag", "chronic_indicator", "diabetes_indicator", "hypertension_indicator", "hyperlipidemia_indicator"]
POLICY_LEVEL_FROM_PM = ["total_members", "si_bucket", "max_age", "pa_rider_indicator",
                        "auto_debit_indicator", "distribution_channel", "customer_zone"]
PROCESSED = ["policies", "members", "claims", "sales_people", "hierarchy", "hierarchy_top",
             "hospitals", "icd_nodes", "icd_edges"]


def read_raw(settings):
    folder = "data_" + settings.get("source", "synthetic")
    read = lambda k: pd.read_csv(path_for(settings, folder, k), dtype=str, keep_default_na=False)
    return read("policy_member_table"), read("sourcing_table"), read("claim_table")


def sp_key(role, name):
    n = normalise_name(name)
    return "%s|%s" % (role, n) if n else ""


def agent_key(code):
    c = str(code).strip().upper()
    return "Agent|" + c if c else ""


def build_hierarchy(src, chains):
    """SalesPerson nodes (managers + agents), REPORTS_TO pairs and the top person per sub-channel (D2, D14, D23).
    Agents are keyed by agent_code (they have codes) and report to the lowest manager of their chain (SM)."""
    people, edges, tops = [], [], []
    code_col = {"area_manager": "area_manager_code", "current_rm_name": "current_rm_code"}
    for sub, chain in chains.items():
        s = src[src["sub_channel"] == sub]
        if s.empty:
            continue
        for i, (role, col) in enumerate(chain):
            k = s[col].map(lambda x, r=role: sp_key(r, x))
            code = s[code_col[col]] if col in code_col else pd.Series("", index=s.index)
            people.append(pd.DataFrame({"sp_key": k, "role": role, "name": s[col].map(normalise_name),
                                        "sub_channel": sub, "code": code}))
            if i == len(chain) - 1:          # agents report to the last manager in the chain
                people.append(pd.DataFrame({
                    "sp_key": s["agent_code"].map(agent_key), "role": "Agent", "name": s["agent_name"].map(normalise_name),
                    "sub_channel": sub, "code": s["agent_code"], "advisor_code": s["advisor_code"], "fls_name": s["fls_name"],
                    "current_supervisor_name": s["current_supervisor_name"],
                    "current_supervisor_code": s["current_supervisor_code"]}))
                edges.append(pd.DataFrame({"sp_key": s["agent_code"].map(agent_key), "boss_key": k, "sub_channel": sub}))
            if i == 0:
                tops.append(pd.DataFrame({"sub_channel": sub, "sp_key": k}))
            else:
                brole, bcol = chain[i - 1]
                edges.append(pd.DataFrame({"sp_key": k, "boss_key": s[bcol].map(lambda x, r=brole: sp_key(r, x)),
                                           "sub_channel": sub}))
    people = pd.concat(people).query("sp_key != ''").drop_duplicates("sp_key").fillna("")
    edges = pd.concat(edges).query("sp_key != '' and boss_key != ''").drop_duplicates(["sp_key", "boss_key"])
    tops = pd.concat(tops).query("sp_key != ''").drop_duplicates()
    return people, edges, tops


def clean_all(settings=None):
    settings = settings or load_settings()
    schema = load_yaml("config/graph_schema_v0.yaml")
    pm, src, ct = read_raw(settings)
    report = {}

    # ---------------- members + policies
    members = pm[["member_id", "policy_number"] + INDICATORS].copy()
    for c in INDICATORS:
        members[c] = members[c].astype(int)
    pol_extra = pm.groupby("policy_number")[POLICY_LEVEL_FROM_PM].first().reset_index()
    any_chronic = members.groupby("policy_number")["chronic_indicator"].max().rename("any_chronic").reset_index()
    policies = src.merge(pol_extra, on="policy_number", how="left").merge(any_chronic, on="policy_number", how="left")
    policies["issue_date"] = pd.to_datetime(policies["policy_issue_date"])
    for c in ["premium", "total_members", "max_age"]:
        policies[c] = pd.to_numeric(policies[c])
    chains = schema["hierarchy"]
    policies["bm_key"] = [sp_key("BM", n) if sub == "Agency" else "" for sub, n in
                          zip(policies["sub_channel"], policies["branch_manager"])]
    policies["sm_key"] = policies["current_rm_name"].map(lambda x: sp_key("SM", x))
    # B6 #8: the seller is a SalesPerson. Synthetic data: agent_code is the seller. Real data: if a manager sells
    # directly, point seller_key at that manager's key here (Q11: which column holds a direct sale).
    policies["seller_key"] = policies["agent_code"].map(agent_key)

    # ---------------- hierarchy
    sales_people, hierarchy, hierarchy_top = build_hierarchy(src, chains)

    # ---------------- claims
    parsed = pd.DataFrame([parse_claim_id(x) for x in ct["claim_id"]])
    report["invalid_claim_ids"] = int((~parsed["valid"]).sum())
    claims = ct.drop(columns=["claim_id"]).join(parsed)
    claims = claims.join(assign_hospital_keys(claims))
    for c in DATE_COLS_CLAIM:
        claims[c] = pd.to_datetime(claims[c].replace("", None))
    for c in ["claimed_amount", "incurred_amount", "patient_age"]:
        claims[c] = pd.to_numeric(claims[c])
    pcols = ["policy_number", "issue_date", "business_type", "agent_code", "new_channel", "sub_channel",
             "city_name", "branch_code", "premium"]
    claims = claims.merge(policies[pcols].rename(columns={"premium": "policy_premium"}), on="policy_number", how="left")
    claims["orphan"] = claims["is_child"] & ~claims["parent_claim_id"].isin(claims["claim_id"])
    claims["los_days"] = (claims["dod"] - claims["doa"]).dt.days
    claims["days_since_inception"] = (claims["doa"] - claims["issue_date"]).dt.days
    claims["intimation_lag_days"] = (claims["claim_intimation_date"] - claims["doa"]).dt.days
    for k in (30, 90, 180):
        claims["early_%d" % k] = claims["days_since_inception"] <= k
    claims["claim_status"] = "open"
    claims.loc[claims["finalclosuredate_date"].notna() & (claims["incurred_amount"] > 0), "claim_status"] = "settled"
    claims.loc[claims["denial_date"].notna(), "claim_status"] = "denied"
    claims.loc[claims["repudiation_date"].notna(), "claim_status"] = "repudiated"
    report["orphan_children"] = int(claims["orphan"].sum())
    report["icd_format_issues"] = check_icd_format(ct)
    report["hospital_key_method"] = claims["hospital_key_method"].value_counts().to_dict()

    # ---------------- hospitals (one row per resolved key)
    g = claims.groupby("hospital_key")
    mode = lambda s: s[s != ""].value_counts().index[0] if (s != "").any() else ""
    hospitals = pd.DataFrame({
        "hospital_name": g["hospital_name_norm"].agg(mode),
        "hospital_city": g["hospital_city"].agg(mode),
        "hospital_state": g["hospital_state"].agg(mode),
        "hospital_pincode": g["hospital_pincode"].agg(mode),
        "rohinicode": g["rohinicode"].agg(mode),
        "hospital_code": g["hospital_code"].agg(mode),
        "n_name_variants": g["hospital_name"].nunique(),
        "n_claims": g.size(),
    }).reset_index()

    # ---------------- ICD tree (only codes present in the claims)
    lv = [("chapter", "icd_chapter"), ("block", "icd_block"), ("level1", "icd_level1"), ("level2", "icd_level2")]
    nodes, edges = [], []
    for i, (level, col) in enumerate(lv):
        d = claims[[col, col + "_desc"]].drop_duplicates(col)
        nodes.append(pd.DataFrame({"icd_key": d[col], "level": level, "code": d[col], "desc": d[col + "_desc"]}))
        if i > 0:
            e = claims[[col, lv[i - 1][1]]].drop_duplicates()
            edges.append(pd.DataFrame({"child": e[col].values, "parent": e[lv[i - 1][1]].values}))
    icd_nodes = pd.concat(nodes, ignore_index=True)
    icd_edges = pd.concat(edges, ignore_index=True)

    tables = {"policies": policies, "members": members, "claims": claims, "sales_people": sales_people,
              "hierarchy": hierarchy, "hierarchy_top": hierarchy_top, "hospitals": hospitals,
              "icd_nodes": icd_nodes, "icd_edges": icd_edges}
    return tables, report


def save_processed(tables, settings):
    folder = path_for(settings, "data_processed")
    for k, df in tables.items():
        df.to_csv(folder / ("%s.csv" % k), index=False)


def load_processed(settings=None):
    """Read data/processed/*.csv back with the right types (used by graph, insights, export)."""
    settings = settings or load_settings()
    folder = path_for(settings, "data_processed")
    t = {k: pd.read_csv(folder / ("%s.csv" % k), dtype=str, keep_default_na=False) for k in PROCESSED}
    p = t["policies"]
    p["issue_date"] = pd.to_datetime(p["issue_date"])
    for c in ["premium", "total_members", "max_age", "any_chronic"]:
        p[c] = pd.to_numeric(p[c])
    m = t["members"]
    for c in INDICATORS:
        m[c] = m[c].astype(int)
    c = t["claims"]
    for col in DATE_COLS_CLAIM + ["issue_date"]:
        c[col] = pd.to_datetime(c[col].replace("", None))
    for col in ["claimed_amount", "incurred_amount", "patient_age", "ext_no", "los_days", "days_since_inception",
                "intimation_lag_days", "policy_premium"]:
        c[col] = pd.to_numeric(c[col])
    for col in ["is_child", "orphan", "valid", "early_30", "early_90", "early_180"]:
        c[col] = c[col] == "True"
    t["hospitals"]["n_claims"] = t["hospitals"]["n_claims"].astype(int)
    return t


def main():
    settings = load_settings()
    tables, report = clean_all(settings)
    save_processed(tables, settings)
    print("processed tables:", {k: len(v) for k, v in tables.items()})
    print("cleaning report:", report)


if __name__ == "__main__":
    main()
