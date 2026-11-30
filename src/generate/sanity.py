"""Task 8: sanity report for the synthetic data (printed and saved to outputs/b1_sanity.txt).

Written by the generator from its own in-memory frames. It is a check that the generator did what
the config asked; it is NOT an insight module, so it may use the planted info it just created.
"""
import numpy as np
import pandas as pd


def _pct(x):
    return "%.1f%%" % (100.0 * x)


def _fill_rates(df):
    s = (df.astype(str).apply(lambda c: c.str.strip()) != "").mean()
    return ", ".join("%s %s" % (k, _pct(v)) for k, v in s.items() if v < 0.999) or "all columns 100%"


def build_report(cfg, pm, src, ct, claims_int, hospitals, inter, truth, elapsed_s):
    L = []
    add = L.append
    sz = cfg["sizes"]
    mp = sz["members_per_policy"]
    exp_members = sz["n_policies"] * float(np.dot(mp["values"], mp["probs"]))
    n_pol, n_mem = src["policy_number"].nunique(), pm["member_id"].nunique()
    parents = ct[~ct["claim_id"].str.contains("/")]
    children = ct[ct["claim_id"].str.contains("/")]

    add("B1 SANITY REPORT  (synthetic data, seed %s)" % truth["_seed"])
    add("=" * 72)
    add("Run time: %.1f s" % elapsed_s)
    add("")
    add("1. ROW COUNTS vs CONFIG (target +/-10%)")
    rows = [("policies", n_pol, sz["n_policies"]), ("members", n_mem, exp_members),
            ("parent claims", len(parents), sz["n_parent_claims"]),
            ("extension claims", len(children), sz["n_extension_claims"]),
            ("hospitals", hospitals.shape[0], sz["n_hospitals"]),
            ("intermediaries", inter.shape[0], cfg["hierarchy"]["agency"]["n_agents"]
             + sum(b["n_agents"] for b in cfg["hierarchy"]["bank"].values()))]
    for name, got, want in rows:
        add("   %-18s %8d  target %8.0f  diff %+6.1f%%  %s" % (name, got, want, 100 * (got / want - 1),
                                                             "OK" if abs(got / want - 1) <= 0.10 else "OUT OF RANGE"))
    add("   rows: policy_member_table %d, sourcing_table %d, claim_table %d" % (len(pm), len(src), len(ct)))
    add("")
    add("2. FILL RATES (columns below 100%)")
    add("   policy_member_table: " + _fill_rates(pm))
    add("   sourcing_table:      " + _fill_rates(src))
    add("   claim_table:         " + _fill_rates(ct))
    add("")

    # ---- portfolio metrics
    pol = src[["policy_number", "policy_issue_date", "business_type", "premium", "agent_code"]].copy()
    pol["policy_issue_date"] = pd.to_datetime(pol["policy_issue_date"])
    c = ct.merge(pol, on="policy_number", how="left")
    c["doa"] = pd.to_datetime(c["doa"])
    c["dsi"] = (c["doa"] - c["policy_issue_date"]).dt.days
    p = c[~c["claim_id"].str.contains("/")]
    prem = src["premium"].sum()
    add("3. PORTFOLIO METRICS")
    add("   claim frequency: %.1f parent claims per 1,000 members; %.3f per policy" % (
        1000 * len(parents) / n_mem, len(parents) / n_pol))
    add("   total premium: Rs %.2f cr | mean premium per policy Rs %.0f" % (prem / 1e7, prem / n_pol))
    add("   claimed amount: median Rs %.0f, mean Rs %.0f (all claims)" % (ct["claimed_amount"].median(),
                                                                         ct["claimed_amount"].mean()))
    st = claims_int.set_index("claim_id")["_status"]
    settled = ct[ct["claim_id"].map(st) == "settled"]
    add("   incurred (settled): median Rs %.0f" % settled["incurred_amount"].median())
    add("   ICR = sum incurred / sum premium = %s   | claimed loss ratio = %s" % (
        _pct(ct["incurred_amount"].sum() / prem), _pct(ct["claimed_amount"].sum() / prem)))
    add("   outcome mix: " + ", ".join("%s %s" % (k, _pct(v)) for k, v in
                                       claims_int["_status"].value_counts(normalize=True).items()))
    add("   ECR-k by business type (parent claims; share with doa - issue_date <= k days):")
    for bt, g in p.groupby("business_type"):
        add("      %-8s n=%5d  ECR-30 %6s  ECR-90 %6s  ECR-180 %6s" % (
            bt, len(g), _pct((g["dsi"] <= 30).mean()), _pct((g["dsi"] <= 90).mean()), _pct((g["dsi"] <= 180).mean())))
    chain_len = children.groupby(children["claim_id"].str.split("/").str[0]).size()
    add("   extensions: %d children on %d parents (%s of parents); extension rate %.3f children/parent; "
        "max chain %d" % (len(children), len(chain_len), _pct(len(chain_len) / len(parents)),
                          len(children) / len(parents), chain_len.max()))
    add("")

    # ---- planted
    add("4. PLANTED SCENARIOS (raw statistics)")
    hcity = hospitals.set_index("hospital_id")["hospital_city"]
    ci = claims_int[~claims_int["_is_child"]].copy()
    ci["_hcity"] = hcity.loc[ci["_hospital_id"]].values
    ci = ci.merge(pol[["policy_number", "agent_code"]], on="policy_number", how="left")

    nx = truth["agent_hospital_nexus"]
    H, city, ag = nx["_hospital_id"], nx["city"], nx["agent_code"]
    city_c = ci[ci["_hcity"] == city]
    agent_c = ci[ci["agent_code"] == ag]
    agent_share = (agent_c["_hospital_id"] == H).mean()
    city_share = (city_c["_hospital_id"] == H).mean()
    claims_per_agent = ci.groupby("agent_code").size().sort_values(ascending=False)
    pols_per_agent = src.groupby("agent_code").size().sort_values(ascending=False)
    hosp_rank = city_c.groupby("_hospital_id").size().sort_values(ascending=False)
    agent_dsi = c[(c["agent_code"] == ag) & ~c["claim_id"].str.contains("/")]
    fresh_all = p[p["business_type"] == "fresh"]
    agent_fresh = agent_dsi[agent_dsi["business_type"] == "fresh"]
    add("   [1] Agent-hospital nexus: agent %s, hospital %s (%s)" % (ag, nx["hospital"]["rohinicode"], city))
    add("       agent claims %d (%d at H) | agent share at H %s vs city share %s -> lift %.1fx (target %.1fx)" % (
        len(agent_c), (agent_c["_hospital_id"] == H).sum(), _pct(agent_share), _pct(city_share),
        agent_share / city_share, nx["target_lift"]))
    add("       agent ECR-90 on fresh policies %s (n=%d) vs all fresh %s" % (
        _pct((agent_fresh["dsi"] <= 90).mean()), len(agent_fresh), _pct((fresh_all["dsi"] <= 90).mean())))
    add("       volume ranks (must not be #1): agent #%d of %d by claims, #%d by policies; hospital #%d of %d in %s" % (
        list(claims_per_agent.index).index(ag) + 1, len(claims_per_agent), list(pols_per_agent.index).index(ag) + 1,
        list(hosp_rank.index).index(H) + 1, len(hosp_rank), city))

    ex = truth["expensive_hospital"]
    blk = ex["icd_block"]
    ci["_block"] = ci["claim_id"].map(ct.set_index("claim_id")["icd_block"])
    ci["_los"] = (ci["dod"] - ci["doa"]).dt.days
    cell = ci[(ci["_hospital_id"] == ex["_hospital_id"]) & (ci["_block"] == blk)]
    peers = ci[(ci["_hcity"] == ex["city"]) & (ci["_block"] == blk) & (ci["_hospital_id"] != ex["_hospital_id"])]
    hr2 = ci[ci["_hcity"] == ex["city"]].groupby("_hospital_id").size().sort_values(ascending=False)
    add("   [2] Expensive hospital %s (%s), block %s: n=%d, median claimed Rs %.0f vs city peers Rs %.0f (n=%d) "
        "-> ratio %.2fx (target %.1fx)" % (ex["hospital"]["rohinicode"], ex["city"], blk, len(cell),
                                           cell["claimed_amount"].median(), peers["claimed_amount"].median(), len(peers),
                                           cell["claimed_amount"].median() / peers["claimed_amount"].median(),
                                           ex["target_cost_multiplier"]))
    add("       median LOS %.1f vs peers %.1f days; hospital volume rank #%d of %d in %s" % (
        cell["_los"].median(), peers["_los"].median(), list(hr2.index).index(ex["_hospital_id"]) + 1, len(hr2),
        ex["city"]))

    nd = truth["non_disclosure"]
    ndc = c[c["claim_id"].isin(nd["claim_ids"])].merge(
        pm[["member_id", "chronic_indicator", "diabetes_indicator", "hypertension_indicator"]], on="member_id")
    add("   [3] Possible non-disclosure: %d claims, days since issue %d-%d, ICD blocks %s, member indicators all 0: %s" % (
        len(ndc), ndc["dsi"].min(), ndc["dsi"].max(), sorted(ndc["icd_block"].unique()),
        bool((ndc[["chronic_indicator", "diabetes_indicator", "hypertension_indicator"]].sum(axis=1) == 0).all())))
    # same pattern anywhere in the data (background should give 0 extra)
    fam_block = {"E10-E14": "diabetes_indicator", "I10-I15": "hypertension_indicator"}
    allp = p.merge(pm[["member_id", "diabetes_indicator", "hypertension_indicator"]], on="member_id")
    allp["_ind"] = [r[fam_block[b]] if b in fam_block else 1 for r, b in
                    zip(allp[["diabetes_indicator", "hypertension_indicator"]].to_dict("records"), allp["icd_block"])]
    pattern = allp[(allp["icd_block"].isin(fam_block)) & (allp["_ind"] == 0) & (allp["dsi"] <= 45)]
    add("       all claims matching the pattern in the full data: %d" % len(pattern))

    ch = truth["extension_chains"]["episodes"]
    lens = [len(e["child_claim_ids"]) for e in ch]
    amt = ct.set_index("claim_id")["claimed_amount"]
    esc = all(all(amt[b] > amt[a] for a, b in zip(e["child_claim_ids"][:-1], e["child_claim_ids"][1:]))
              for e in ch)
    bg_len = chain_len.drop([e["parent_claim_id"][1:] for e in ch], errors="ignore")
    add("   [4] Extension chains: %d episodes, lengths %s, child amounts strictly escalating: %s; "
        "background max chain %d" % (len(ch), lens, esc, bg_len.max()))

    add("   [5] Hierarchy ambiguity (same role+name, more than one boss):")
    for a in truth["hierarchy_ambiguity"]:
        sub = src[src[a["column"]] == a["name"]]
        add("       %s %-22s bosses in sourcing_table: %s" % (a["role"], a["name"], sorted(sub[a["boss_column"]].unique())))
    # data-wide check: any other (role, name) with more than one boss?
    checks = [("zonal_manager", None), ("regional_manager", "zonal_manager"), ("area_manager", "regional_manager"),
              ("branch_manager", "area_manager"), ("current_rm_name", "branch_manager")]
    n_amb = 0
    for col, boss in checks:
        if boss is None:
            continue
        g = src[src[col] != ""].groupby(col)[boss].nunique()
        n_amb += int((g > 1).sum())
    add("       names with >1 boss in the whole sourcing_table: %d (expected %d)" % (
        n_amb, len(truth["hierarchy_ambiguity"])))
    return "\n".join(L)
