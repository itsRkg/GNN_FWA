"""Peer benchmarks: agent-hospital lift (shrunk) and hospital cost index vs same-city peers.

Lift (docs/03 §2): (agent's claims at H / agent's claims in H's city) / (city's claims at H / city's claims).
Shrunk lift = (observed + m) / (expected + m), expected = agent's city claims x city share of H, so a pair
with 1-2 claims can't look extreme. Only parent claims are counted.
Cost index: hospital's median claimed amount for an ICD block / median of the OTHER hospitals in the same
city for that block; only cells with >= min_cell_claims claims.
"""
import pandas as pd


def agent_hospital_lift(claims, cfg):
    lc = cfg["lift"]
    p = claims[~claims["is_child"] & (claims["agent_code"] != "")]
    pair = p.groupby(["agent_code", "hospital_city", "hospital_key"]).size().rename("n_pair")
    agent_city = p.groupby(["agent_code", "hospital_city"]).size().rename("n_agent_city")
    hosp = p.groupby(["hospital_city", "hospital_key"]).size().rename("n_hosp")
    city = p.groupby("hospital_city").size().rename("n_city")
    t = pair.reset_index().merge(agent_city.reset_index(), on=["agent_code", "hospital_city"]) \
        .merge(hosp.reset_index(), on=["hospital_city", "hospital_key"]).merge(city.reset_index(), on="hospital_city")
    t["agent_share %"] = 100 * t["n_pair"] / t["n_agent_city"]
    t["city_share %"] = 100 * t["n_hosp"] / t["n_city"]
    t["lift"] = t["agent_share %"] / t["city_share %"]
    t["expected"] = t["n_agent_city"] * t["n_hosp"] / t["n_city"]
    t["lift_shrunk"] = (t["n_pair"] + lc["shrink_m"]) / (t["expected"] + lc["shrink_m"])
    t["eligible"] = (t["n_agent_city"] >= lc["min_agent_city_claims"]) & (t["n_pair"] >= lc["min_pair_claims"])
    t = t.sort_values(["eligible", "lift_shrunk"], ascending=[False, False]).reset_index(drop=True)
    return t.round({"agent_share %": 1, "city_share %": 1, "lift": 2, "expected": 2, "lift_shrunk": 2})


def hospital_cost_index(claims, cfg):
    p = claims[~claims["is_child"]]
    cell = p.groupby(["hospital_city", "icd_block", "hospital_key"]).agg(
        n=("claim_id", "size"), median_claimed=("claimed_amount", "median"), median_los=("los_days", "median"))
    cell = cell.reset_index()
    cell = cell[cell["n"] >= cfg["cost_index"]["min_cell_claims"]]
    rows = []
    for r in cell.to_dict("records"):
        peers = p[(p["hospital_city"] == r["hospital_city"]) & (p["icd_block"] == r["icd_block"])
                  & (p["hospital_key"] != r["hospital_key"])]
        r["peer_n"] = len(peers)
        r["peer_median_claimed"] = peers["claimed_amount"].median()
        r["peer_median_los"] = peers["los_days"].median()
        rows.append(r)
    t = pd.DataFrame(rows)
    t["cost_index"] = (t["median_claimed"] / t["peer_median_claimed"]).round(2)
    return t.sort_values("cost_index", ascending=False).reset_index(drop=True)


def hospital_summary(t):
    c, h = t["claims"], t["hospitals"]
    p = c[~c["is_child"]]
    g = p.groupby("hospital_key").agg(claims=("claim_id", "size"), claimed=("claimed_amount", "sum"),
                                      median_claimed=("claimed_amount", "median"),
                                      early_fresh=("early_90", lambda s: s[p.loc[s.index, "business_type"] == "fresh"].mean()))
    settled = c[c["claim_status"] == "settled"].groupby("hospital_key")[["claimed_amount", "incurred_amount"]].sum()
    g["deduction %"] = 100 * (1 - settled["incurred_amount"] / settled["claimed_amount"])
    g["New business early claim rate (90 days) %"] = 100 * g.pop("early_fresh")
    out = h[["hospital_key", "hospital_name", "hospital_city", "rohinicode"]].merge(g.reset_index(), on="hospital_key")
    return out.sort_values("claims", ascending=False).round(1).reset_index(drop=True)
