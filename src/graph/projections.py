"""Derived relations (no new data). AGENT_HOSPITAL: seller (SalesPerson) -> hospital, weighted by claim count and sum.

Counts only parent claims (an extension belongs to the same episode, so it must not double-count the agent's
choice of hospital).
"""


def agent_hospital_table(claims):
    p = claims[~claims["is_child"] & (claims["agent_code"] != "")]
    g = p.groupby(["agent_code", "hospital_key"])
    return g.agg(n_claims=("claim_id", "size"), claimed_sum=("claimed_amount", "sum")).reset_index()


def add_agent_hospital(G, claims):
    t = agent_hospital_table(claims)
    for r in t.to_dict("records"):
        u, v = "SalesPerson:Agent|" + r["agent_code"].upper(), "Hospital:" + r["hospital_key"]
        if u in G and v in G:
            G.add_edge(u, v, etype="AGENT_HOSPITAL", n_claims=int(r["n_claims"]), claimed_sum=float(r["claimed_sum"]))
    return G
