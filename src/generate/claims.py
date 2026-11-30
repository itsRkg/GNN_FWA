"""Task 6: background claims, extension (child) claims, outcomes and incurred_amount.

Claims are first built as an internal frame (one row per claim, internal columns start with '_'),
planted scenarios are added to the same frame (scenarios.py), and only then are outcomes, hospital
fields and ICD columns written (finalise_claims). This keeps every claim, planted or not, on the
same code path for dates, fill rates and outcomes.
"""
import numpy as np
import pandas as pd

from src.generate.hierarchy import CodePool
from src.generate.hospitals import apply_hospital_fields

CLAIM_COLUMNS = [
    "claim_id", "policy_number", "member_id", "claim_intimation_date", "claimed_amount",
    "icd_chapter", "icd_chapter_desc", "icd_block", "icd_block_desc",
    "icd_level1", "icd_level1_desc", "icd_level2", "icd_level2_desc", "procedure_description",
    "hospital_name", "hospital_code", "hospital_city", "hospital_state", "rohinicode", "hospital_pincode",
    "doa", "dod", "bank_name", "tpa_name", "patient_age",
    # post_decision fields (bible rule 8): outcomes, never scoring inputs
    "incurred_amount", "repudiation_date", "denial_date", "lastaction_date", "finalclosuredate_date",
]
INDICATORS = ["diabetes_indicator", "hypertension_indicator", "hyperlipidemia_indicator"]


# ------------------------------------------------------------------ helpers
def member_frame(cfg, pol, mem):
    """Members joined with the policy fields needed for claims, plus exposure in days."""
    win = cfg["window"]
    m = mem.merge(pol[["policy_number", "issue_date", "business_type", "city_name", "agent_code"]],
                  on="policy_number", how="left")
    end = pd.Timestamp(win["claims_until"])
    m["_exposure"] = np.minimum(win["policy_term_days"], (end - m["issue_date"]).dt.days).clip(lower=0)
    return m


def age_hazard(age, hz):
    return np.where(age < 18, hz["child"], np.where(age <= 45, hz["adult_young"],
                    np.where(age <= 60, hz["adult_mid"], hz["senior"])))


def icd_weights(cfg, icd, age, indicators, allow_chronic=True):
    """ICD sampling weights for one member (synthetic): age effect + chronic-indicator effect."""
    c = cfg["claims"]
    w = icd["weight"].values.copy()
    om = c["older_code_age_mult"]
    older_mult = om["lt40"] if age < 40 else om["40to59"] if age < 60 else om["ge60"]
    w = np.where(icd["older"].values, w * older_mult, w)
    fam = icd["chronic_family"].values
    for ind in INDICATORS:
        sel = fam == ind
        if not allow_chronic:
            w[sel] = 0.0
        else:
            w[sel] *= c["chronic_code_mult_if_indicator"] if indicators[ind] else c["chronic_code_mult_if_not"]
    return w / w.sum()


def sample_los(rng, los_mean):
    return int(max(1, round(los_mean * rng.lognormal(0, 0.35))))


def claimed_amount(cfg, rng, base, los, los_mean, city_factor, hosp_mult):
    c = cfg["claims"]
    amt = (base * c["amount_scale"] * city_factor * hosp_mult
           * (los / los_mean) ** c["los_amount_power"] * rng.lognormal(0, c["amount_sigma"]))
    return float(round(amt))


def amount_for(cfg, rng, icd_row, los, hospital_row, city_factor):
    return claimed_amount(cfg, rng, icd_row["base_amount"], los, icd_row["los_mean"],
                          city_factor[hospital_row["hospital_city"]], hospital_row["cost_mult"])


# ------------------------------------------------------------------ background parent claims
def background_parent_claims(cfg, rng, members, icd, hospitals, n, claim_codes, tag="bg"):
    c = cfg["claims"]
    from src.generate.hospitals import pick_hospitals
    w = members["_exposure"].values * age_hazard(members["_age"].values, c["member_hazard_by_age"])
    w = w * np.where(members["chronic_indicator"].values == 1, c["chronic_hazard_mult"], 1.0)
    idx = rng.choice(members.index.values, size=n, p=w / w.sum())
    injury = icd["icd_chapter"].values == c["injury_chapter"]
    fam = icd["chronic_family"].values
    block_days = c["background_no_chronic_before_days"]
    wait = c["fresh_waiting_days"]
    rows = []
    for i in idx:
        m = members.loc[i]
        exp_days = int(m["_exposure"])
        offset = int(rng.integers(0, exp_days))
        inds = {k: m[k] for k in INDICATORS}
        p = icd_weights(cfg, icd, m["_age"], inds)
        j = int(rng.choice(len(icd), p=p))
        # A16: fresh policies -> no non-injury admission inside the waiting period (background)
        if m["business_type"] == "fresh" and offset < wait and not injury[j]:
            if exp_days > wait:
                offset = int(rng.integers(wait, exp_days))
            else:
                p2 = np.where(injury, p, 0.0)
                j = int(rng.choice(len(icd), p=p2 / p2.sum()))
        # background never produces a "possible non-disclosure" pattern (keeps scenario 3 clean)
        if fam[j] and not inds[fam[j]] and offset <= block_days:
            if exp_days > block_days + 1:
                offset = int(rng.integers(block_days + 1, exp_days))
            else:
                p2 = icd_weights(cfg, icd, m["_age"], inds, allow_chronic=False)
                j = int(rng.choice(len(icd), p=p2))
        rows.append({"_member_idx": i, "_offset": offset, "_icd_idx": j})
    df = pd.DataFrame(rows)
    df["_hospital_id"] = pick_hospitals(rng, hospitals, members.loc[df["_member_idx"], "city_name"].values,
                                        cfg["hospital"]["same_city_share"])
    return build_claim_rows(cfg, rng, df, members, icd, hospitals, claim_codes, tag)


def build_claim_rows(cfg, rng, df, members, icd, hospitals, claim_codes, tag):
    """Turn (_member_idx, _offset, _icd_idx, _hospital_id) rows into internal parent-claim rows."""
    cities = pd.DataFrame(cfg["cities"]).set_index("city")["cost_factor"]
    h = hospitals.set_index("hospital_id")
    out = []
    for r in df.to_dict("records"):
        m = members.loc[r["_member_idx"]]
        ic = icd.iloc[r["_icd_idx"]]
        hr = h.loc[r["_hospital_id"]]
        doa = m["issue_date"] + pd.Timedelta(days=int(r["_offset"]))
        los = sample_los(rng, ic["los_mean"])
        out.append({
            "claim_id": claim_codes.code(),
            "policy_number": m["policy_number"], "member_id": m["member_id"],
            "doa": doa, "dod": doa + pd.Timedelta(days=los),
            "_icd_idx": int(r["_icd_idx"]), "_hospital_id": int(r["_hospital_id"]),
            "claimed_amount": amount_for(cfg, rng, ic, los, hr, cities),
            "_age_at_issue": int(m["_age"]), "_issue_date": m["issue_date"],
            "_is_child": False, "_parent_id": "", "_ext_no": 0, "_tag": tag,
        })
    return pd.DataFrame(out)


# ------------------------------------------------------------------ extensions (child claims)
def make_children(cfg, rng, parent, n_children, amount_fracs=None):
    """Child claims for one parent. Ids per D13: '<parent digits>/<n>', n can skip.
    amount_fracs: list of multipliers on the PREVIOUS claim (planted chains); default = background rule."""
    e = cfg["extensions"]
    until = pd.Timestamp(cfg["window"]["claims_until"])
    digits = parent["claim_id"][1:]
    rows, prev_dod, prev_amt, n = [], parent["dod"], parent["claimed_amount"], 0
    for k in range(n_children):
        n += 2 if (k > 0 and rng.random() < e["skip_number_prob"]) else 1
        doa = prev_dod + pd.Timedelta(days=int(rng.integers(e["gap_days"][0], e["gap_days"][1] + 1)))
        if doa > until:
            break
        los = int(rng.integers(e["los"][0], e["los"][1] + 1))
        if amount_fracs is None:
            amt = parent["claimed_amount"] * rng.uniform(*e["amount_frac"])
        else:
            amt = prev_amt * amount_fracs[k]
        row = dict(parent)
        row.update({"claim_id": "%s/%d" % (digits, n), "doa": doa, "dod": doa + pd.Timedelta(days=los),
                    "claimed_amount": float(round(amt)), "_is_child": True,
                    "_parent_id": parent["claim_id"], "_ext_no": n})
        rows.append(row)
        prev_dod, prev_amt = row["dod"], row["claimed_amount"]
    return rows


def background_extensions(cfg, rng, parents, icd, n_target):
    """Pick parents (weighted by the ICD's mean LOS) and give them 1-4 children until ~n_target."""
    e = cfg["extensions"]
    lens, probs = [int(k) for k in e["chain_len_probs"]], list(e["chain_len_probs"].values())
    w = icd["los_mean"].values[parents["_icd_idx"].values].astype(float)
    order = rng.choice(parents.index.values, size=len(parents), replace=False, p=w / w.sum())
    rows, total = [], 0
    for i in order:
        if total >= n_target:
            break
        k = int(rng.choice(lens, p=probs))
        k = min(k, n_target - total)
        ch = make_children(cfg, rng, parents.loc[i].to_dict(), k)
        rows.extend(ch)
        total += len(ch)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ outcomes + final columns
def _pick_range(rng, ranges):
    probs = [r["prob"] for r in ranges]
    r = ranges[int(rng.choice(len(ranges), p=probs))]["range"]
    return int(rng.integers(r[0], r[1] + 1))


def add_outcomes(cfg, rng, claims):
    """Intimation date, outcome, post-decision dates and incurred_amount (A1)."""
    c = cfg["claims"]
    until = pd.Timestamp(cfg["window"]["claims_until"])
    snap = pd.Timestamp(cfg["window"]["snapshot_date"])
    oc = c["outcome_probs"]
    keys, probs = list(oc.keys()), list(oc.values())
    D = lambda d: pd.Timedelta(days=int(d))
    rec = {k: [] for k in ["claim_intimation_date", "incurred_amount", "repudiation_date", "denial_date",
                           "lastaction_date", "finalclosuredate_date", "_status"]}
    for r in claims.itertuples(index=False):
        intim = min(r.doa + D(_pick_range(rng, c["intimation_lag"])), snap)
        if (until - r.doa).days < c["recent_open_days"] and rng.random() < c["recent_open_prob"]:
            status = "open"
        else:
            status = keys[int(rng.choice(len(keys), p=probs))]
        rep = den = closure = last = pd.NaT
        if status == "settled":
            closure = r.dod + D(rng.integers(*c["closure_days_after_dod"]))
            last = closure
        elif status == "repudiated":
            rep = r.dod + D(rng.integers(*c["repudiation_days_after_dod"]))
            last = rep
            closure = rep + D(rng.integers(*c["final_closure_after_decision"]))
        elif status == "denied":
            den = intim + D(rng.integers(*c["denial_days_after_intimation"]))
            last = den
            closure = den + D(rng.integers(*c["final_closure_after_decision"]))
        # anything decided after the extract date is not visible yet -> still open
        if status != "open" and (last > snap):
            status, rep, den, closure, last = "open", pd.NaT, pd.NaT, pd.NaT, pd.NaT
        if status != "open" and closure > snap:
            closure = pd.NaT
        if status == "open":
            span = max((snap - intim).days, 0)
            last = intim + D(rng.integers(0, span + 1))
            incurred = r.claimed_amount * rng.uniform(*c["open_reserve_frac"])
        elif status == "settled":
            incurred = r.claimed_amount * rng.uniform(*c["settled_incurred_frac"])
        else:
            incurred = 0.0
        for k, v in zip(rec.keys(), [intim, float(round(incurred)), rep, den, last, closure, status]):
            rec[k].append(v)
    for k, v in rec.items():
        claims[k] = v
    return claims


def finalise_claims(cfg, rng, claims, icd, hospitals):
    """Internal claim frame -> claim_table (+ the internal frame, for the sanity report)."""
    c = cfg["claims"]
    claims = claims.sort_values(["doa", "claim_id"]).reset_index(drop=True)
    ic = icd.iloc[claims["_icd_idx"].values].reset_index(drop=True)
    for col in ["icd_chapter", "icd_chapter_desc", "icd_block", "icd_block_desc",
                "icd_level1", "icd_level1_desc", "icd_level2", "icd_level2_desc"]:
        claims[col] = ic[col].values
    claims["procedure_description"] = ic["proc"].map(c["procedure_labels"]).values
    claims = apply_hospital_fields(cfg, rng, claims, hospitals)
    claims = add_outcomes(cfg, rng, claims)
    n = len(claims)
    tpa = ["%s%02d" % (c["tpa"]["label_prefix"], i + 1) for i in range(c["tpa"]["n"])]
    bank = ["%s%02d" % (c["bank"]["label_prefix"], i + 1) for i in range(c["bank"]["n"])]
    tw = rng.dirichlet(np.ones(len(tpa)) * 2)
    bw = rng.dirichlet(np.ones(len(bank)) * 2)
    claims["tpa_name"] = rng.choice(tpa, size=n, p=tw)
    claims["bank_name"] = rng.choice(bank, size=n, p=bw)
    years = ((claims["doa"] - claims["_issue_date"]).dt.days // 365).astype(int)
    claims["patient_age"] = claims["_age_at_issue"] + years
    # children belong to the same episode: same TPA, bank as the parent
    par = claims.set_index("claim_id")
    child = claims["_is_child"].values
    for col in ["tpa_name", "bank_name"]:
        claims.loc[child, col] = par.loc[claims.loc[child, "_parent_id"], col].values
    for col in ["claimed_amount", "incurred_amount"]:
        claims[col] = claims[col].round().astype("int64")      # whole rupees
    table = claims.copy()
    for col in ["doa", "dod", "claim_intimation_date", "repudiation_date", "denial_date",
                "lastaction_date", "finalclosuredate_date"]:
        table[col] = pd.to_datetime(table[col]).dt.strftime("%Y-%m-%d").fillna("")
    return table[CLAIM_COLUMNS].copy(), claims


def new_claim_code_pool(rng):
    return CodePool(rng, "C", 7)
