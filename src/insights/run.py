"""B3 entry point: metrics, roll-ups, peers, flags, featured cards and stories.

    python -m src.insights.run

Writes outputs/tables/*.csv, outputs/insights.json (featured cards for the HTML / PDF) and outputs/b3_stories.md.
Featured examples are picked FROM THE OUTPUTS (top lift, top cost index, top signal score ...), never from
the planted ground-truth file (bible rule 7).
"""
import json

import pandas as pd

from src.clean.pipeline import load_processed
from src.common import load_settings, load_yaml, path_for
from src.graph.build import load_graph
from src.insights import cards, flags, hierarchy, metrics, peers


def _lakh(x):
    return "Rs %.2f lakh" % (x / 1e5)


def _los_sentence(hc):
    los_ratio = hc["median_los"] / hc["peer_median_los"]
    if hc["cost_index"] / los_ratio >= 1.3:
        return "- Median stay %.0f days vs %.0f for peers: stays are similar or only slightly longer, so most of the gap is price." % (
            hc["median_los"], hc["peer_median_los"])
    return "- Median stay %.0f days vs %.0f for peers: much of the gap is longer stays." % (hc["median_los"], hc["peer_median_los"])


def compute(settings=None):
    settings = settings or load_settings()
    cfg = load_yaml("config/insights.yaml")
    chains = load_yaml("config/graph_schema_v0.yaml")["hierarchy"]
    t = load_processed(settings)
    G = load_graph(settings)
    ecr_days = cfg["ecr_days"]
    out = {
        "kpis": metrics.kpis(t),
        "ecr_by_business_type": metrics.ecr_by_business_type(t["claims"], cfg["business_type_labels"]),
        "channel_summary": metrics.channel_summary(t, ecr_days),
        "icd_mix": metrics.icd_mix(t["claims"]),
        "monthly_trend": metrics.monthly_trend(t["claims"]),
        "hierarchy_rollup": hierarchy.rollup(t, chains, ecr_days, cfg["min_claims_ecr"]),
        "agent_hospital_lift": peers.agent_hospital_lift(t["claims"], cfg),
        "hospital_cost_index": peers.hospital_cost_index(t["claims"], cfg),
        "hospital_summary": peers.hospital_summary(t),
    }
    fl = flags.claim_flags(t, cfg, out["agent_hospital_lift"], out["hospital_cost_index"])
    out["flag_summary"], out["signal_score_distribution"] = flags.flag_summary(fl, cfg["flag_labels"])
    keep = ["claim_id", "policy_number", "member_id", "agent_code", "hospital_key", "hospital_city", "icd_block",
            "doa", "days_since_inception", "business_type", "claimed_amount", "los_days", "los_z",
            "episode_extensions"] + flags.FLAG_COLS + ["signal_score"]
    out["claim_flags"] = fl[keep].sort_values(["signal_score", "claimed_amount"], ascending=False)
    out["data_quality"], amb = cards.data_quality(t, G)

    # ---------------- featured examples (picked from outputs)
    lift = out["agent_hospital_lift"]
    top_pair = lift[lift["eligible"]].iloc[0]
    top_cost = out["hospital_cost_index"].iloc[0]
    par = fl[~fl["is_child"]].sort_values(["signal_score", "claimed_amount", "claim_id"], ascending=[False, False, True])
    c1 = par.iloc[0]["claim_id"]
    nd = par[par["f_non_disclosure"] & (par["claim_id"] != c1)]
    c2 = nd.iloc[0]["claim_id"] if len(nd) else par.iloc[1]["claim_id"]
    normal = par[(par["signal_score"] == 0) & (par["claim_status"] == "settled")].copy()
    normal["d"] = (normal["claimed_amount"] - normal["claimed_amount"].median()).abs()
    c3 = normal.sort_values(["d", "claim_id"]).iloc[0]["claim_id"]
    ch = fl[~fl["is_child"]].copy()
    last_amt = fl[fl["is_child"]].sort_values("ext_no").groupby("parent_claim_id")["claimed_amount"].last()
    ch["escalation"] = ch["claim_id"].map(last_amt) / ch["claimed_amount"]
    chain_row = ch.sort_values(["episode_extensions", "escalation"], ascending=False).iloc[0]
    featured = {
        "agent": cards.agent_card(t, fl, lift, top_pair["agent_code"], ecr_days),
        "agent_hospital": top_pair.to_dict(),
        "agent_chain": cards._chain_labels(G, sorted(t["policies"].loc[t["policies"]["agent_code"] == top_pair["agent_code"],
                                                                       "policy_number"])[0]),
        "hospital": cards.hospital_360(t, fl, out["hospital_cost_index"], top_cost["hospital_key"]),
        "hospital_cell": top_cost.to_dict(),
        "claims": [cards.claim_360(t, G, fl, out["hospital_cost_index"], c, cfg["flag_labels"], cfg["business_type_labels"])
                   for c in (c1, c2, c3)],
        "policy": cards.policy_card(t, G, fl.set_index("claim_id").loc[c1, "policy_number"]),
        "chain": cards.claim_360(t, G, fl, out["hospital_cost_index"], chain_row["claim_id"], cfg["flag_labels"],
                                 cfg["business_type_labels"]),
        "hierarchy_ambiguities": amb,
        "graph": {"nodes": G.number_of_nodes(), "edges": G.number_of_edges(),
                  "node_types": pd.Series([d["ntype"] for _, d in G.nodes(data=True)]).value_counts().to_dict(),
                  "edge_types": pd.Series([d["etype"] for _, _, d in G.edges(data=True)]).value_counts().to_dict()},
    }
    return out, featured, t, G, cfg


def write_stories(out, f, path):
    k = dict(zip(out["kpis"]["metric"], out["kpis"]["value"]))
    e = out["ecr_by_business_type"].set_index("Business type")
    e90 = "Early claim rate, 90 days %"
    a, ah = f["agent"], f["agent_hospital"]
    h, hc = f["hospital"], f["hospital_cell"]
    fs = out["flag_summary"].set_index("flag")
    n_any = int((out["claim_flags"]["signal_score"] > 0).sum())
    n_all = len(out["claim_flags"])
    c1, c2, c3 = f["claims"]
    chain = f["chain"]
    L = [
        "# B3 stories (synthetic data — numbers come from the B3 outputs, not from the planted truth)",
        "",
        "All findings are **review signals**, not accusations. Synthetic data.",
        "",
        "## Portfolio",
        "- %s policies, %s members, premium Rs %s crore. %s claims (+%s extension claims on the same hospital stays)." % (
            f"{k['Policies']:,}", f"{k['Members covered']:,}", k["Premium (Rs crore)"], f"{k['Number of claims']:,}", f"{k['Extension claims']:,}"),
        "- Loss ratio %s%% (claimed loss ratio %s%%). Average claim Rs %s. %s%% of decided claims were rejected." % (
            k["Loss ratio %"], k["Claimed loss ratio %"], f"{k['Average claim (Rs)']:,}", k["Rejected (repudiated + denied) % of decided"]),
        "- Early claim rate (within 90 days of policy start): new business %s%%, renewal %s%%, port/rollover %s%%." % (
            e.loc["New business", e90], e.loc["Renewal", e90], e.loc["Port/rollover", e90]),
        "",
        "## Agent story (policy 360 / onboarding card)",
        "- Agent %s (%s, %s, branch %s): %d policies (%d new business), %d claims, LR %s%%." % (
            a["agent_code"], a["agent_name"], a["sub_channel"], a["branch"], a["policies"], a["new_business_policies"],
            a["claims"], a["LR %"]),
        "- New business early claim rate %s%% vs %s%% for the %s." % (a["nb_early_claim_rate"], a["peer_nb_early_claim_rate"],
                                                                      a["peer_group"]),
        "- %d of the agent's %d claims in %s (%.0f%%) went to %s, which takes %.1f%% of the city's claims -> lift %.1fx." % (
            ah["n_pair"], ah["n_agent_city"], ah["hospital_city"], ah["agent_share %"], a["top_hospitals"][0]["hospital"],
            ah["city_share %"], ah["lift"]),
        "",
        "## Hospital 360",
        "- %s (%s): median claimed %s for ICD block %s vs %s at other %s hospitals -> cost index %.2fx (n=%d vs %d peers)." % (
            h["name"], h["city"], _lakh(hc["median_claimed"]), hc["icd_block"], _lakh(hc["peer_median_claimed"]), h["city"],
            hc["cost_index"], hc["n"], hc["peer_n"]),
        _los_sentence(hc),
        "",
        "## Claim 360 examples",
    ]
    for c in (c1, c2, c3):
        L.append("- %s: %s policy, admitted %d days after issue, %s; claimed %s (%s%% of the city median for the block); "
                 "signals: %s." % (c["claim_id"], c["business_type"], c["days_since_issue"], c["icd"], _lakh(c["claimed_amount"]),
                                   int(c["cost_vs_city %"]), ", ".join(c["signals"]) or "none"))
    L += [
        "",
        "## Extension chain",
        "- Episode %s: %d claims, amounts %s." % (chain["episode"][0]["claim_id"], len(chain["episode"]),
                                                 " -> ".join(_lakh(x["claimed"]) for x in chain["episode"])),
        "",
        "## Review signals across the book",
    ]
    for flag, r in fs.iterrows():
        L.append("- %s: %d claims (%.2f%%)" % (r["signal"], r["claims"], r["share of claims %"]))
    L.append("- %d of %d claims (%.1f%%) trip at least one signal; these are the review queue." % (n_any, n_all, 100 * n_any / n_all))
    L += ["", "## Data quality"]
    for r in out["data_quality"].to_dict("records"):
        L.append("- %s: %s %s" % (r["check"], r["count"], ("(" + r["detail"] + ")") if r["detail"] else ""))
    text = "\n".join(L) + "\n"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return text


def main():
    settings = load_settings()
    out, featured, _, _, _ = compute(settings)
    folder = path_for(settings, "output_tables")
    for name, df in out.items():
        df.to_csv(folder / ("%s.csv" % name), index=False)
    with open(path_for(settings, "outputs") / "insights.json", "w", encoding="utf-8") as fh:
        json.dump(featured, fh, indent=1, default=str)
    print(write_stories(out, featured, path_for(settings, "outputs", "b3_stories")))


if __name__ == "__main__":
    main()
