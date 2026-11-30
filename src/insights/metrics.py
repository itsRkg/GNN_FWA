"""Portfolio metrics (docs/03 §2). Plain pandas.

Loss ratio = sum incurred / sum written premium (D12; firm term, was "ICR"). Early claim rate (k days) = share of
PARENT claims with doa - issue_date <= k, always by
business type (D8). incurred_amount and claim_status are post_decision: used here only for portfolio metrics.
"""
import pandas as pd


def parents(claims):
    return claims[~claims["is_child"]]


def kpis(t):
    c, p = t["claims"], parents(t["claims"])
    prem = t["policies"]["premium"].sum()
    decided = c[c["claim_status"] != "open"]
    rows = [
        ("Policies", len(t["policies"])),
        ("Members covered", len(t["members"])),
        ("Premium (Rs crore)", round(prem / 1e7, 2)),
        ("Number of claims", len(p)),
        ("Extension claims", int(c["is_child"].sum())),
        ("Claims per 1,000 members", round(1000 * len(p) / len(t["members"]), 1)),
        ("Claimed (Rs crore)", round(c["claimed_amount"].sum() / 1e7, 2)),
        ("Incurred (Rs crore)", round(c["incurred_amount"].sum() / 1e7, 2)),
        ("Loss ratio %", round(100 * c["incurred_amount"].sum() / prem, 1)),
        ("Claimed loss ratio %", round(100 * c["claimed_amount"].sum() / prem, 1)),
        ("Average claim (Rs)", round(c["claimed_amount"].mean())),
        ("Rejected (repudiated + denied) % of decided", round(
            100 * decided["claim_status"].isin(["repudiated", "denied"]).mean(), 1)),
    ]
    return pd.DataFrame(rows, columns=["metric", "value"], dtype=object)


def ecr_by_business_type(claims, labels=None):
    """Early claim rate by business type; business types shown with display labels (B6 #14)."""
    p = parents(claims)
    g = p.groupby("business_type")
    out = pd.DataFrame({"claims": g.size(),
                        "Early claim rate, 30 days %": g["early_30"].mean() * 100,
                        "Early claim rate, 90 days %": g["early_90"].mean() * 100,
                        "Early claim rate, 180 days %": g["early_180"].mean() * 100}).round(1).reset_index()
    order = {"fresh": 0, "port": 1, "renewal": 2}
    out = out.sort_values("business_type", key=lambda s: s.map(order)).reset_index(drop=True)
    out["business_type"] = out["business_type"].map(labels or {}).fillna(out["business_type"])
    return out.rename(columns={"business_type": "Business type", "claims": "Claims"})


def channel_summary(t, ecr_days=90):
    pol, c = t["policies"], t["claims"]
    p = parents(c)
    g_pol = pol.groupby("sub_channel").agg(policies=("policy_number", "size"), premium=("premium", "sum"))
    g_c = c.groupby("sub_channel").agg(incurred=("incurred_amount", "sum"))
    fresh = p[p["business_type"] == "fresh"]
    col = "New business early claim rate (%d days) %%" % ecr_days
    g_e = fresh.groupby("sub_channel")["early_%d" % ecr_days].mean().rename(col) * 100
    out = g_pol.join(p.groupby("sub_channel").size().rename("claims")).join(g_c).join(g_e)
    out["Loss ratio %"] = 100 * out["incurred"] / out["premium"]
    out["premium (Rs cr)"] = out["premium"] / 1e7
    out = out[["policies", "premium (Rs cr)", "claims", "Loss ratio %", col]].round(1).reset_index()
    return out.rename(columns={"sub_channel": "Sub-channel", "policies": "Policies", "premium (Rs cr)": "Premium (Rs cr)",
                               "claims": "Number of claims"})


def icd_mix(claims, top=10):
    p = parents(claims)
    g = p.groupby(["icd_block", "icd_block_desc"]).agg(claims=("claim_id", "size"),
                                                         median_claimed=("claimed_amount", "median"),
                                                         median_los=("los_days", "median"))
    g["share %"] = 100 * g["claims"] / len(p)
    return g.sort_values("claims", ascending=False).head(top).round(1).reset_index()


def monthly_trend(claims):
    p = parents(claims).copy()
    p["month"] = p["doa"].dt.to_period("M").astype(str)
    return p.groupby("month").agg(claims=("claim_id", "size"), claimed=("claimed_amount", "sum")).reset_index()
