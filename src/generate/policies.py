"""Task 4: policies + members -> policy_member_table (policy x member) and sourcing_table (policy).

Health indicators are member-level (D18). Member age is internal only (A15): it is used for the
indicators, the premium and later patient_age, but it is not a column in the output.
"""
import numpy as np
import pandas as pd

from src.generate.hierarchy import CodePool

POLICY_MEMBER_COLUMNS = [
    "policy_number", "member_id", "issue_date", "total_members", "chronic_indicator", "customer_zone",
    "diabetes_indicator", "si_bucket", "distribution_channel", "max_age", "pa_rider_indicator",
    "ped_flag", "hyperlipidemia_indicator", "hypertension_indicator", "auto_debit_indicator",
]
SOURCING_COLUMNS = [
    "policy_number", "new_channel", "sub_channel", "business_category",
    "zonal_manager", "regional_manager", "area_manager", "area_manager_code", "branch_manager",
    "branch_name", "branch_code", "current_rm_name", "current_rm_code",
    "current_supervisor_name", "current_supervisor_code",
    "agent_code", "agent_name", "advisor_code", "fls_name", "agency_partner_code", "agency_partner_name",
    "noc_policy_issue_date", "policy_issue_date", "product_name", "plan_name", "policy_variant",
    "business_type", "zone", "state_name", "city_name", "premium",
]
INDICATORS = ["diabetes_indicator", "hypertension_indicator", "hyperlipidemia_indicator"]


def _choice_dict(rng, d, size):
    keys = list(d.keys())
    return rng.choice(keys, size=size, p=np.array(list(d.values()), dtype=float))


def _age_band(age):
    return 0 if age < 30 else 1 if age < 45 else 2 if age < 60 else 3


def _member_ages(rng, n, mcfg):
    """Family composition: self, spouse, children, then parents (synthetic)."""
    lo, hi = mcfg["single_self_age"] if n == 1 else mcfg["self_age"]
    self_age = int(rng.integers(lo, hi + 1))
    ages = [self_age]
    if n >= 2:
        sp = self_age + rng.normal(mcfg["spouse_age_offset_mean"], mcfg["spouse_age_offset_sd"])
        ages.append(int(np.clip(round(sp), 18, mcfg["max_age"])))
    n_child = min(max(n - 2, 0), 2)
    for _ in range(n_child):
        top = max(0, min(mcfg["child_age_max"], self_age - 20))
        ages.append(int(rng.integers(0, top + 1)))
    for _ in range(max(n - 4, 0)):
        off = rng.integers(mcfg["parent_age_offset"][0], mcfg["parent_age_offset"][1] + 1)
        ages.append(int(min(self_age + off, mcfg["max_age"])))
    return ages


def make_policies(cfg, rng, inter, n, policy_codes, member_codes,
                  forced_agent_code=None, forced_business_type=None):
    """Create n policies. Returns (policies_df, members_df). Internal columns start with '_'."""
    win = cfg["window"]
    pcfg, mcfg = cfg["policy"], cfg["member"]
    cities = pd.DataFrame(cfg["cities"]).set_index("city")
    city_p = (cities["weight"] / cities["weight"].sum())

    # --- seller
    if forced_agent_code is None:
        ch = pd.DataFrame(cfg["channels"])
        subs = rng.choice(ch["sub_channel"].values, size=n, p=ch["share"].values)
        agent_idx = np.empty(n, dtype=int)
        for sub in np.unique(subs):
            pool = inter.index[inter["sub_channel"] == sub].values
            w = inter.loc[pool, "_weight"].values
            sel = subs == sub
            agent_idx[sel] = rng.choice(pool, size=sel.sum(), p=w / w.sum())
    else:
        agent_idx = np.repeat(inter.index[inter["agent_code"] == forced_agent_code][0], n)
    pol = inter.loc[agent_idx].reset_index(drop=True).copy()

    # --- policy fields
    start, end = pd.Timestamp(win["issue_start"]), pd.Timestamp(win["issue_end"])
    days = (end - start).days
    pol["issue_date"] = start + pd.to_timedelta(rng.integers(0, days + 1, size=n), unit="D")
    pol["policy_number"] = [policy_codes.code() for _ in range(n)]
    same = rng.random(n) < cfg["customer_city_same_as_seller"]
    pol["city_name"] = np.where(same, pol["_city"].values,
                                rng.choice(city_p.index.values, size=n, p=city_p.values))
    pol["state_name"] = cities.loc[pol["city_name"], "state"].values
    pol["zone"] = cities.loc[pol["city_name"], "zone"].values
    pol["business_type"] = (np.repeat(forced_business_type, n) if forced_business_type
                            else _choice_dict(rng, pcfg["business_type"], n))
    for col, dist in pcfg["products"].items():
        pol[col] = _choice_dict(rng, dist, n)
    si = pd.DataFrame(pcfg["si_buckets"])
    si_idx = rng.choice(len(si), size=n, p=si["prob"].values)
    pol["si_bucket"] = si["si_bucket"].values[si_idx]
    base_rate = si["base_rate"].values[si_idx]
    pol["pa_rider_indicator"] = (rng.random(n) < pcfg["pa_rider_rate"]).astype(int)
    pol["auto_debit_indicator"] = (rng.random(n) < pcfg["auto_debit_rate"]).astype(int)
    mp = cfg["sizes"]["members_per_policy"]
    pol["total_members"] = rng.choice(mp["values"], size=n, p=mp["probs"])

    # --- members
    pr = pcfg["premium"]
    members, premiums, max_ages = [], [], []
    for i in range(n):
        ages = _member_ages(rng, int(pol.at[i, "total_members"]), mcfg)
        prem = 0.0
        for age in ages:
            band = _age_band(age)
            m = {"policy_number": pol.at[i, "policy_number"], "member_id": member_codes.code(), "_age": age}
            for ind in INDICATORS:
                m[ind] = int(rng.random() < mcfg["indicator_prob"][ind][band])
            m["chronic_indicator"] = int(any(m[k] for k in INDICATORS) or rng.random() < mcfg["other_chronic_prob"])
            m["ped_flag"] = m["chronic_indicator"]          # A14 (B6): member-level PED flag
            prem += pr["child_factor"] if age < 18 else np.exp(pr["age_slope"] * (age - 35))
            members.append(m)
        disc = max(1 - pr["family_discount_per_member"] * (len(ages) - 1), pr["family_discount_floor"])
        premiums.append(round(base_rate[i] * prem * disc * rng.lognormal(0, pr["noise_sigma"])))
        max_ages.append(max(ages))
    pol["premium"] = premiums
    pol["max_age"] = max_ages
    pol["policy_issue_date"] = pol["issue_date"]
    pol["noc_policy_issue_date"] = pol["issue_date"]
    pol["customer_zone"] = pol["zone"]
    pol["distribution_channel"] = pol["new_channel"]  # A13
    mem = pd.DataFrame(members)
    return pol, mem


def to_tables(pol, mem):
    """Policy and member frames -> the two source tables (dates as ISO strings)."""
    pm = mem.merge(pol, on="policy_number", how="left")
    pm["issue_date"] = pm["issue_date"].dt.strftime("%Y-%m-%d")
    policy_member_table = pm[POLICY_MEMBER_COLUMNS].copy()
    s = pol.copy()
    for c in ["policy_issue_date", "noc_policy_issue_date"]:
        s[c] = s[c].dt.strftime("%Y-%m-%d")
    sourcing_table = s[SOURCING_COLUMNS].copy()
    return policy_member_table, sourcing_table


def new_code_pools(rng):
    return CodePool(rng, "P", 8), CodePool(rng, "M", 9)
