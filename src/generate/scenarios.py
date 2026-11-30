"""Task 7: planted scenarios (D24). Every parameter comes from config/synthetic.yaml -> planted.

The ids of planted entities go to data/synthetic/_planted_truth.json. Only src/checks may read that
file (bible rule 7); the generator just writes it.

1 agent-hospital nexus   2 expensive hospital   3 possible non-disclosure
4 extension chains       5 hierarchy-name ambiguity (D15)
"""
import numpy as np
import pandas as pd

from src.generate.claims import build_claim_rows, make_children
from src.generate.hospitals import pick_hospitals

INDICATORS = ["diabetes_indicator", "hypertension_indicator", "hyperlipidemia_indicator"]


def _hosp_info(hospitals, hid):
    r = hospitals.set_index("hospital_id").loc[hid]
    return {"rohinicode": r["rohinicode"], "hospital_code": r["hospital_code"],
            "hospital_name": r["hospital_name"], "hospital_city": r["hospital_city"],
            "hospital_pincode": r["hospital_pincode"]}


# ------------------------------------------------------------------ 5. hierarchy ambiguity
def plant_hierarchy_ambiguity(cfg, rng, inter):
    """Give a second person the same name as an existing one at the same role, under a different boss."""
    boss_col = {"AM": "regional_manager", "BM": "area_manager", "SM": "branch_manager"}
    truth, touched_bosses = [], set()
    for spec in cfg["planted"]["hierarchy_ambiguity"]:
        col, role = spec["column"], spec["role"]
        bcol = boss_col[role]
        sub = inter[(inter["new_channel"] == spec["new_channel"]) & (inter[col] != "")]
        people = sub[[col, bcol]].drop_duplicates()
        people = people[~people[col].isin(touched_bosses) & ~people[bcol].isin(touched_bosses)]
        people = people.sample(frac=1.0, random_state=int(rng.integers(1 << 31))).reset_index(drop=True)
        keep = people.iloc[0]
        other = people[people[bcol] != keep[bcol]].iloc[0]
        inter.loc[inter[col] == other[col], col] = keep[col]       # the rename creates the collision
        touched_bosses.update([keep[col], keep[bcol], other[bcol]])
        truth.append({"new_channel": spec["new_channel"], "role": role, "column": col,
                      "name": keep[col], "boss_column": bcol,
                      "bosses": sorted([keep[bcol], other[bcol]]), "renamed_from": other[col]})
    return inter, truth


# ------------------------------------------------------------------ 1. agent-hospital nexus (pick agent)
def pick_nexus_agent(cfg, rng, inter, pol):
    s = cfg["planted"]["agent_hospital_nexus"]
    counts = pol.groupby("agent_code").size()
    ag = inter[inter["new_channel"] == s["new_channel"]].copy()
    ag["n_pol"] = ag["agent_code"].map(counts).fillna(0)
    lo, hi = np.quantile(ag["n_pol"], s["agent_volume_pct"])
    cand = ag[(ag["n_pol"] >= lo) & (ag["n_pol"] <= hi)]
    return cand.iloc[int(rng.integers(len(cand)))]["agent_code"]


def plant_nexus_claims(cfg, rng, agent_code, members, claims_bg, icd, hospitals, claim_codes):
    s = cfg["planted"]["agent_hospital_nexus"]
    N = s["n_claims"]
    # claims are counted by hospital city
    hcity = hospitals.set_index("hospital_id")["hospital_city"]
    bg = claims_bg.copy()
    bg["_hcity"] = hcity.loc[bg["_hospital_id"]].values
    bg["_agent"] = members.loc[members.set_index("member_id").index.get_indexer(bg["member_id"]), "agent_code"].values
    # the nexus hospital sits in the city where most of the agent's customers live
    agent_city = members.loc[members["agent_code"] == agent_code, "city_name"].mode().iloc[0]
    city_claims = bg[bg["_hcity"] == agent_city]
    vol = city_claims.groupby("_hospital_id").size().sort_values(ascending=False)
    A0 = int((bg["_agent"] == agent_code).sum())
    C0 = len(city_claims)
    r = s["target_lift"] * (A0 + N) / (C0 + N)
    lo, hi = s["hospital_city_rank"]
    chosen, k = None, None
    for rank in range(lo, len(vol) + 1):
        hid = vol.index[rank - 1]
        a0 = int(((bg["_agent"] == agent_code) & (bg["_hospital_id"] == hid)).sum())
        c0 = int(vol.iloc[rank - 1])
        kk = int(round((r * c0 - a0) / (1 - r)))
        # "mostly at one hospital", and the hospital must not become #1 in its city by volume
        if 0.6 * N <= kk <= 0.95 * N and c0 + kk < 0.9 * vol.iloc[0]:
            chosen, k = hid, kk
            break
    if chosen is None:
        raise RuntimeError("no hospital in %s fits the nexus lift target; adjust planted config" % agent_city)
    # members of the agent's fresh policies with room for an early claim
    a, b = s["doa_offset_days"]
    pool = members[(members["agent_code"] == agent_code) & (members["business_type"] == s["business_type"])
                   & (members["_exposure"] > b)]
    pick = rng.choice(pool.index.values, size=N, replace=len(pool) < N)
    codes = icd.index[icd["icd_level2"].isin([c.replace(".", "") for c in s["icd_codes"]])].values
    w = icd.loc[codes, "weight"].values
    others = vol.index[vol.index != chosen].values
    ow = hospitals.set_index("hospital_id").loc[others, "popularity"].values
    rows = []
    for t, mi in enumerate(pick):
        hid = chosen if t < k else int(rng.choice(others, p=ow / ow.sum()))
        rows.append({"_member_idx": mi, "_offset": int(rng.integers(a, b + 1)),
                     "_icd_idx": int(rng.choice(codes, p=w / w.sum())), "_hospital_id": int(hid)})
    planted = build_claim_rows(cfg, rng, pd.DataFrame(rows), members, icd, hospitals, claim_codes, "nexus")
    truth = {"agent_code": agent_code, "city": agent_city, "hospital": _hosp_info(hospitals, chosen),
             "_hospital_id": int(chosen), "n_planted_claims": N, "n_planted_at_hospital": k,
             "target_lift": s["target_lift"], "claim_ids": planted["claim_id"].tolist()}
    return planted, truth


# ------------------------------------------------------------------ 3. possible non-disclosure
def plant_non_disclosure(cfg, rng, members, icd, hospitals, claim_codes, exclude_agent):
    s = cfg["planted"]["non_disclosure"]
    a, b = s["doa_offset_days"]
    ok = ((members[INDICATORS + ["chronic_indicator"]].sum(axis=1) == 0)
          & (members["_age"] >= s["min_member_age"])
          & members["business_type"].isin(s["business_types"])
          & (members["_exposure"] > b) & (members["agent_code"] != exclude_agent))
    pick = rng.choice(members.index[ok].values, size=s["n_claims"], replace=False)
    fams = list(s["codes"].keys())
    rows = []
    for t, mi in enumerate(pick):
        fam = fams[t % len(fams)]
        code = s["codes"][fam][int(rng.integers(len(s["codes"][fam])))].replace(".", "")
        rows.append({"_member_idx": mi, "_offset": int(rng.integers(a, b + 1)),
                     "_icd_idx": int(icd.index[icd["icd_level2"] == code][0])})
    df = pd.DataFrame(rows)
    df["_hospital_id"] = pick_hospitals(rng, hospitals, members.loc[df["_member_idx"], "city_name"].values,
                                        cfg["hospital"]["same_city_share"])
    planted = build_claim_rows(cfg, rng, df, members, icd, hospitals, claim_codes, "non_disclosure")
    return planted, {"claim_ids": planted["claim_id"].tolist(), "window_days": [a, b],
                     "families": fams}


# ------------------------------------------------------------------ 2. expensive hospital
def plant_expensive_hospital(cfg, rng, claims, members, icd, hospitals, claim_codes, exclude_city,
                             exclude_hospital):
    s = cfg["planted"]["expensive_hospital"]
    h = hospitals.set_index("hospital_id")
    claims = claims.copy()
    claims["_hcity"] = h.loc[claims["_hospital_id"], "hospital_city"].values
    claims["_block"] = icd["icd_block"].values[claims["_icd_idx"].values]
    in_block = claims["_block"] == s["icd_block"]
    # largest city by block volume, other than the nexus city
    city_vol = claims[in_block & (claims["_hcity"] != exclude_city)].groupby("_hcity").size()
    city = city_vol.idxmax()
    vol = claims[claims["_hcity"] == city].groupby("_hospital_id").size().sort_values(ascending=False)
    lo, hi = s["hospital_city_rank"]
    cand = [hid for hid in vol.index[lo - 1:hi] if h.loc[hid, "tier"] == "mid" and hid != exclude_hospital]
    hid = int(cand[0])
    # add claims so the cell has at least min_cell_claims
    have = int((in_block & (claims["_hospital_id"] == hid)).sum())
    need = max(0, s["min_cell_claims"] - have)
    codes = icd.index[icd["icd_block"] == s["icd_block"]].values
    w = icd.loc[codes, "weight"].values
    pool = members[(members["city_name"] == city) & (members["_age"] >= 18) & (members["_exposure"] > 30)]
    rows = []
    for mi in rng.choice(pool.index.values, size=need, replace=False):
        exp_days = int(pool.at[mi, "_exposure"])
        rows.append({"_member_idx": mi, "_offset": int(rng.integers(30, exp_days)),
                     "_icd_idx": int(rng.choice(codes, p=w / w.sum())), "_hospital_id": hid})
    added = build_claim_rows(cfg, rng, pd.DataFrame(rows), members, icd, hospitals, claim_codes, "expensive")
    added["_hcity"], added["_block"] = city, s["icd_block"]
    claims = pd.concat([claims, added], ignore_index=True)
    # re-price the whole cell at ~cost_multiplier x the city-peer median (LOS untouched)
    peers = (claims["_hcity"] == city) & (claims["_block"] == s["icd_block"]) & (claims["_hospital_id"] != hid)
    peer_median = float(claims.loc[peers, "claimed_amount"].median())
    cell = (claims["_hospital_id"] == hid) & (claims["_block"] == s["icd_block"])
    claims.loc[cell, "claimed_amount"] = np.round(
        peer_median * s["cost_multiplier"] * rng.lognormal(0, s["amount_sigma"], size=int(cell.sum())))
    claims.loc[cell & (claims["_tag"] == "bg"), "_tag"] = "expensive_repriced"
    truth = {"hospital": _hosp_info(hospitals, hid), "_hospital_id": hid, "city": city,
             "icd_block": s["icd_block"], "target_cost_multiplier": s["cost_multiplier"],
             "n_added_claims": need, "claim_ids": claims.loc[cell, "claim_id"].tolist()}
    return claims.drop(columns=["_hcity", "_block"]), truth


# ------------------------------------------------------------------ 4. extension chains
def plant_extension_chains(cfg, rng, parents, icd, exclude_ids):
    s = cfg["planted"]["extension_chains"]
    until = pd.Timestamp(cfg["window"]["claims_until"])
    codes = [c.replace(".", "") for c in s["parent_codes"]]
    max_n = s["n_extensions"][1]
    parent_code = pd.Series(icd["icd_level2"].values[parents["_icd_idx"].values], index=parents.index)
    ok = (parents["_tag"] == "bg") & ~parents["claim_id"].isin(exclude_ids) & parent_code.isin(codes)
    ok &= parents["dod"] <= until - pd.Timedelta(days=max_n * 20)
    pick = rng.choice(parents.index[ok].values, size=s["n_episodes"], replace=False)
    rows, truth = [], []
    for i in pick:
        k = int(rng.integers(s["n_extensions"][0], s["n_extensions"][1] + 1))
        fr = list(rng.uniform(s["escalation"][0], s["escalation"][1], size=k))
        ch = make_children(cfg, rng, parents.loc[i].to_dict(), k, amount_fracs=fr)
        for c in ch:
            c["_tag"] = "chain"
        rows.extend(ch)
        truth.append({"parent_claim_id": parents.at[i, "claim_id"], "child_claim_ids": [c["claim_id"] for c in ch]})
    return pd.DataFrame(rows), {"episodes": truth}
