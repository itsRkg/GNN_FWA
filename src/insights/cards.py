"""Card builders: plain dicts / DataFrames reused by the static HTML (B4), the app (B5) and the PDF.

policy_card, agent_card, claim_360, hospital_360, data_quality. Inputs: processed tables `t`, flagged claims,
lift / cost tables and (where useful) the graph. Never reads the planted ground-truth file (bible rule 7).
"""
import pandas as pd

from src.graph.queries import hierarchy_ambiguities, sourcing_chain

LAKH = 1e5


def _chain_labels(G, policy_number):
    out = []
    for n in sourcing_chain(G, "Policy:" + policy_number)[1:]:
        d = G.nodes[n]
        if d["ntype"] == "SalesPerson" and d.get("role") == "Agent":
            out.append("Agent %s (%s)" % (d.get("code"), (d.get("name") or "").title()))
        elif d["ntype"] == "SalesPerson":
            out.append("%s %s" % (d["role"], d["name"]))
        else:
            out.append("%s %s" % (d["ntype"], d["key"]))
    return out


def policy_card(t, G, policy_number):
    p = t["policies"].set_index("policy_number").loc[policy_number]
    mem = t["members"][t["members"]["policy_number"] == policy_number]
    cl = t["claims"][t["claims"]["policy_number"] == policy_number]
    return {
        "policy_number": policy_number, "issue_date": p["issue_date"].strftime("%Y-%m-%d"),
        "business_type": p["business_type"], "product": "%s / %s / %s" % (p["product_name"], p["plan_name"], p["policy_variant"]),
        "si_bucket": p["si_bucket"], "members": int(p["total_members"]), "max_age": int(p["max_age"]),
        "premium": float(p["premium"]), "city": p["city_name"],
        "members_with_declared_chronic": int(mem["chronic_indicator"].sum()),
        "claims": int((~cl["is_child"]).sum()), "claimed": float(cl["claimed_amount"].sum()),
        "sourcing_chain": _chain_labels(G, policy_number),
    }


def agent_card(t, flagged, lift, agent_code, ecr_days=90):
    pol = t["policies"]
    mine = pol[pol["agent_code"] == agent_code]
    c = flagged
    par = c[~c["is_child"]]
    a = par[par["agent_code"] == agent_code]
    col = "early_%d" % ecr_days
    fresh = lambda d: d[d["business_type"] == "fresh"]
    branch = mine["branch_code"].iloc[0]
    sub = mine["sub_channel"].iloc[0]
    peers = par[(par["branch_code"] == branch) & (par["agent_code"] != agent_code)] if branch else \
        par[(par["sub_channel"] == sub) & (par["agent_code"] != agent_code)]
    lt = lift[lift["agent_code"] == agent_code].head(5)
    h = t["hospitals"].set_index("hospital_key")["hospital_name"]
    top = [{"hospital": h.get(r["hospital_key"], r["hospital_key"]), "city": r["hospital_city"],
            "claims": int(r["n_pair"]), "agent_share %": r["agent_share %"], "city_share %": r["city_share %"],
            "lift": r["lift"]} for r in lt.to_dict("records")]
    inc = c[c["agent_code"] == agent_code]["incurred_amount"].sum()
    return {
        "agent_code": agent_code, "agent_name": mine["agent_name"].iloc[0], "sub_channel": sub,
        "branch": mine["branch_name"].iloc[0] or "-", "policies": len(mine),
        "new_business_policies": int((mine["business_type"] == "fresh").sum()),
        "premium": float(mine["premium"].sum()), "claims": len(a),
        "LR %": round(100 * inc / mine["premium"].sum(), 1),
        "nb_early_claim_rate": round(100 * fresh(a)[col].mean(), 1) if len(fresh(a)) else None,
        "peer_nb_early_claim_rate": round(100 * fresh(peers)[col].mean(), 1),
        "peer_group": "same branch" if branch else "same sub-channel",
        "top_hospitals": top,
        "flagged_claims": int((a["signal_score"] > 0).sum()),
    }


def claim_360(t, G, flagged, cost, claim_id, labels, bt_labels=None):
    c = flagged.set_index("claim_id")
    r = c.loc[claim_id]
    par = flagged[~flagged["is_child"]]
    peers = par[(par["hospital_city"] == r["hospital_city"]) & (par["icd_block"] == r["icd_block"])]
    m = t["members"].set_index("member_id").loc[r["member_id"]]
    hosp = t["hospitals"].set_index("hospital_key").loc[r["hospital_key"]]
    ci = cost[(cost["hospital_key"] == r["hospital_key"]) & (cost["icd_block"] == r["icd_block"])]
    episode = r["parent_claim_id"] if r["is_child"] else claim_id
    ep = flagged[(flagged["claim_id"] == episode) | (flagged["parent_claim_id"] == episode)].sort_values("doa")
    earlier = flagged[(flagged["member_id"] == r["member_id"]) & (flagged["doa"] < r["doa"]) & ~flagged["is_child"]]
    from src.insights.flags import FLAG_COLS
    return {
        "claim_id": claim_id, "policy_number": r["policy_number"],
        "business_type": (bt_labels or {}).get(r["business_type"], r["business_type"]),
        "issue_date": r["issue_date"].strftime("%Y-%m-%d"), "doa": r["doa"].strftime("%Y-%m-%d"),
        "dod": r["dod"].strftime("%Y-%m-%d"), "days_since_issue": int(r["days_since_inception"]),
        "intimation_lag_days": int(r["intimation_lag_days"]),
        "icd": "%s %s > %s > %s %s" % (r["icd_chapter"], r["icd_chapter_desc"], r["icd_block"], r["icd_level2"], r["icd_level2_desc"]),
        "los_days": int(r["los_days"]), "block_median_los": float(par[par["icd_block"] == r["icd_block"]]["los_days"].median()),
        "claimed_amount": float(r["claimed_amount"]), "city_block_median": float(peers["claimed_amount"].median()),
        "cost_vs_city %": round(100 * r["claimed_amount"] / peers["claimed_amount"].median(), 0),
        "hospital": "%s, %s" % (hosp["hospital_name"], hosp["hospital_city"]),
        "hospital_cost_index_for_block": float(ci["cost_index"].iloc[0]) if len(ci) else None,
        "member_declared": {k: int(m[k]) for k in ["ped_flag", "chronic_indicator", "diabetes_indicator",
                                                   "hypertension_indicator", "hyperlipidemia_indicator"]},
        "patient_age": int(r["patient_age"]),
        "earlier_claims_of_member": len(earlier),
        "episode": [{"claim_id": e["claim_id"], "doa": e["doa"].strftime("%Y-%m-%d"), "claimed": float(e["claimed_amount"])}
                    for e in ep.to_dict("records")],
        "sourcing_chain": _chain_labels(G, r["policy_number"]),
        "signals": [labels[f] for f in FLAG_COLS if bool(r[f])],
        "signal_score": int(r["signal_score"]),
    }


def hospital_360(t, flagged, cost, hospital_key, top=5):
    h = t["hospitals"].set_index("hospital_key").loc[hospital_key]
    p = flagged[~flagged["is_child"] & (flagged["hospital_key"] == hospital_key)]
    feeders = p.groupby(["agent_code"]).size().sort_values(ascending=False).head(top)
    settled = flagged[(flagged["hospital_key"] == hospital_key) & (flagged["claim_status"] == "settled")]
    return {
        "hospital_key": hospital_key, "name": h["hospital_name"], "city": h["hospital_city"],
        "rohinicode": h["rohinicode"], "claims": len(p), "claimed": float(p["claimed_amount"].sum()),
        "deduction %": round(100 * (1 - settled["incurred_amount"].sum() / settled["claimed_amount"].sum()), 1)
        if len(settled) else None,
        "cost_index_cells": cost[cost["hospital_key"] == hospital_key][
            ["icd_block", "n", "median_claimed", "peer_median_claimed", "cost_index", "median_los", "peer_median_los"]
        ].to_dict("records"),
        "top_blocks": p["icd_block"].value_counts().head(top).to_dict(),
        "top_feeding_agents": feeders.to_dict(),
    }


def data_quality(t, G):
    c = t["claims"]
    amb = hierarchy_ambiguities(G)
    method = c["hospital_key_method"].value_counts()
    unresolved = t["hospitals"][t["hospitals"]["hospital_key"].str.startswith(("CODE:", "NAME:"))]
    rows = [
        ("Hierarchy names under more than one boss", len(amb),
         "; ".join("%s %s -> %s" % (a["role"], a["name"], " / ".join(b.split("|")[1] for b in a["bosses"])) for a in amb)),
        ("Extension claims whose parent is missing (orphans)", int(c["orphan"].sum()), ""),
        ("Claim rows with ROHINI code on the row", int(method.get("rohini", 0)), "%.1f%%" % (100 * method.get("rohini", 0) / len(c))),
        ("Claim rows linked to ROHINI via hospital code / name", int(method.get("via_code", 0) + method.get("via_name", 0)), ""),
        ("Claim rows that could not be linked to a ROHINI code", int(method.get("code_only", 0) + method.get("name_only", 0)),
         "%d extra hospital records created" % len(unresolved)),
        ("Hospital name spellings (distinct raw names / hospitals)", int(c["hospital_name"].nunique()),
         "%d hospitals" % (len(t["hospitals"]) - len(unresolved))),
        ("Claim rows with hospital_code filled", int((c["hospital_code"] != "").sum()), "%.1f%%" % (100 * (c["hospital_code"] != "").mean())),
    ]
    return pd.DataFrame(rows, columns=["check", "count", "detail"]), amb
