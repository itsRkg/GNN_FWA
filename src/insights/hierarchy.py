"""Hierarchy roll-ups: sub-channel -> ... -> agent, with each node compared to its siblings (median).

One row per node of the sourcing tree. node_id is the path (so two people with the same name under different
bosses stay separate here; the ambiguity itself is reported by the data-quality panel).
"""
import numpy as np
import pandas as pd

from src.clean.text import normalise_name


def policy_paths(policies, chains):
    """Long table: policy_number, depth, node_id, parent_id, label, role."""
    rows = []
    for sub, chain in chains.items():
        p = policies[policies["sub_channel"] == sub]
        if p.empty:
            continue
        parent = pd.Series("ALL", index=p.index)
        cur = pd.Series(sub, index=p.index)
        rows.append(pd.DataFrame({"policy_number": p["policy_number"], "depth": 1, "node_id": cur,
                                  "parent_id": parent, "label": sub, "role": "Channel"}))
        levels = [(role, col) for role, col in chain] + [("Agent", "agent_code")]
        for depth, (role, col) in enumerate(levels, start=2):
            lab = p[col] if col == "agent_code" else p[col].map(normalise_name)
            if col == "agent_code":
                lab = p["agent_code"] + " " + p["agent_name"].map(normalise_name)
            nxt = cur + "/" + role + ":" + lab
            rows.append(pd.DataFrame({"policy_number": p["policy_number"], "depth": depth, "node_id": nxt,
                                      "parent_id": cur, "label": lab, "role": role}))
            cur = nxt
    return pd.concat(rows, ignore_index=True)


def rollup(t, chains, ecr_days=90, min_claims=5):
    pol, c = t["policies"], t["claims"]
    par = c[~c["is_child"]]
    fresh = par[par["business_type"] == "fresh"]
    per_pol = pd.DataFrame({"policy_number": pol["policy_number"], "premium": pol["premium"]}).set_index("policy_number")
    per_pol["claims"] = par.groupby("policy_number").size()
    per_pol["incurred"] = c.groupby("policy_number")["incurred_amount"].sum()
    per_pol["fresh_claims"] = fresh.groupby("policy_number").size()
    per_pol["fresh_early"] = fresh.groupby("policy_number")["early_%d" % ecr_days].sum()
    per_pol = per_pol.fillna(0).reset_index()
    paths = policy_paths(pol, chains).merge(per_pol, on="policy_number")
    g = paths.groupby(["node_id", "parent_id", "label", "role", "depth"])
    out = g.agg(policies=("policy_number", "size"), premium=("premium", "sum"), claims=("claims", "sum"),
                incurred=("incurred", "sum"), fresh_claims=("fresh_claims", "sum"),
                fresh_early=("fresh_early", "sum")).reset_index()
    out["Loss ratio %"] = (100 * out["incurred"] / out["premium"]).round(1)
    col = "New business early claim rate (%d days) %%" % ecr_days
    out[col] = np.where(out["fresh_claims"] >= min_claims,
                        (100 * out["fresh_early"] / out["fresh_claims"].clip(lower=1)).round(1), np.nan)
    # B6 #5: peers = siblings under the same boss, EXCLUDING the node itself; need >= 2 qualifying peers
    peer = []
    for node, parent in zip(out["node_id"], out["parent_id"]):
        vals = out.loc[(out["parent_id"] == parent) & (out["node_id"] != node), col].dropna()
        peer.append(vals.median() if len(vals) >= 2 else np.nan)
    out["peers_median_early_claim_rate"] = np.round(peer, 1)
    out["gap_vs_peers_pts"] = (out[col] - out["peers_median_early_claim_rate"]).round(1)
    return out.sort_values(["depth", "node_id"]).reset_index(drop=True)
