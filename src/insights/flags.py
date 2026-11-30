"""Claim-level review signals: six simple rules. signal_score = number of rules a claim trips (no model).

All inputs are known at intimation (bible rule 8): dates, ICD, hospital, agent, member indicators and the
claimed amount. incurred_amount / claim status are NOT used.
"""
import numpy as np
import pandas as pd

FLAG_COLS = ["f_early_claim", "f_non_disclosure", "f_high_cost_hospital", "f_agent_hospital",
             "f_los_outlier", "f_long_chain"]


def claim_flags(t, cfg, lift, cost):
    c = t["claims"].copy()
    fc = cfg["flags"]
    is_parent = ~c["is_child"]

    # 1 early claim on a new policy (renewals are excluded: an early renewal claim is normal, D8)
    e = fc["early_claim"]
    c["f_early_claim"] = is_parent & c["business_type"].isin(e["business_types"]) & (c["days_since_inception"] <= e["max_days"])

    # 2 chronic diagnosis soon after issue while the member's indicator = 0 (D18)
    m = t["members"].set_index("member_id")
    nd = fc["non_disclosure"]
    c["f_non_disclosure"] = False
    for fam in nd["families"]:
        in_fam = (c["icd_block"] == fam["block"]) if "block" in fam else (c["icd_level1"] == fam["level1"])
        ind = c["member_id"].map(m[fam["indicator"]]).fillna(1)
        c["f_non_disclosure"] |= is_parent & in_fam & (ind == 0) & (c["days_since_inception"] <= nd["max_days"])

    # 3 hospital x ICD block cost index high
    hi = cost[cost["cost_index"] >= cfg["cost_index"]["flag_at"]][["hospital_key", "icd_block"]]
    key = c["hospital_key"] + "|" + c["icd_block"]
    c["f_high_cost_hospital"] = key.isin(hi["hospital_key"] + "|" + hi["icd_block"])

    # 4 agent-hospital concentration (shrunk lift, minimum volume)
    lf = lift[lift["eligible"] & (lift["lift_shrunk"] >= cfg["lift"]["flag_at"])]
    c["f_agent_hospital"] = is_parent & (c["agent_code"] + "|" + c["hospital_key"]).isin(lf["agent_code"] + "|" + lf["hospital_key"])

    # 5 LOS outlier within the ICD block (robust z: median / MAD, spread at least 1 day)
    med = c.groupby("icd_block")["los_days"].transform("median")
    mad = c.groupby("icd_block")["los_days"].transform(lambda s: (s - s.median()).abs().median())
    spread = np.maximum(1.4826 * mad, 1.0)
    c["los_z"] = ((c["los_days"] - med) / spread).round(2)
    c["f_los_outlier"] = c["los_z"] >= fc["los_outlier_z"]

    # 6 long extension chain (flag the whole episode)
    n_ext = c[c["is_child"]].groupby("parent_claim_id").size()
    episode = np.where(c["is_child"], c["parent_claim_id"], c["claim_id"])
    c["episode_extensions"] = pd.Series(episode, index=c.index).map(n_ext).fillna(0).astype(int)
    c["f_long_chain"] = c["episode_extensions"] >= fc["long_chain_min_extensions"]

    c["signal_score"] = c[FLAG_COLS].sum(axis=1)
    return c


def flag_summary(flagged, labels):
    p = flagged
    rows = [{"signal": labels[f], "flag": f, "claims": int(p[f].sum()),
             "share of claims %": round(100 * p[f].mean(), 2)} for f in FLAG_COLS]
    dist = p["signal_score"].value_counts().sort_index()
    return pd.DataFrame(rows), dist.rename_axis("signal_score").reset_index(name="claims")
