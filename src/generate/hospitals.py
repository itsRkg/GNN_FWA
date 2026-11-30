"""Task 5: hospital master (internal only). Hospital fields are written on claim rows (A7).

Fill rates and spelling variants are applied per claim row (apply_hospital_fields), so that
entity resolution in B2 has realistic gaps to deal with (D4: rohinicode -> hospital_code -> name+pincode).
"""
import numpy as np
import pandas as pd
from faker import Faker



def name_variant(rng, name):
    """One spelling variant of a hospital name (synthetic noise for entity resolution)."""
    variants = [
        lambda t: t.upper(),
        lambda t: t.lower(),
        lambda t: t.replace("Hospital", "Hosp."),
        lambda t: t.replace(" ", "  ", 1),
        lambda t: t + " Pvt Ltd",
        lambda t: t.replace("Multispeciality", "Multi Speciality").replace("Superspeciality", "Super Speciality"),
        lambda t: " " + t + " ",
    ]
    out = variants[int(rng.integers(len(variants)))](name)
    return out if out != name else name.upper()


def build_hospitals(cfg, rng, seed):
    hc = cfg["hospital"]
    cities = pd.DataFrame(cfg["cities"])
    n = cfg["sizes"]["n_hospitals"]
    fake = Faker("en_IN")
    fake.seed_instance(seed + 1)
    tiers = pd.DataFrame(hc["tiers"])
    per_city = np.maximum(1, np.round(n * cities["weight"] / cities["weight"].sum()).astype(int))
    rows, used_names = [], set()
    k = 0
    for (_, c), m in zip(cities.iterrows(), per_city):
        for _ in range(int(m)):
            k += 1
            while True:
                nm = "%s %s" % (fake.last_name(), hc["name_suffixes"][int(rng.integers(len(hc["name_suffixes"])))])
                if nm not in used_names:
                    used_names.add(nm)
                    break
            t = tiers.iloc[int(rng.choice(len(tiers), p=tiers["prob"].values))]
            rows.append({
                "hospital_id": k,                                     # internal id
                "hospital_name": nm,
                "rohinicode": "ROH%06d" % int(rng.integers(1, 10 ** 6)),   # A6: made-up format
                "hospital_code": "HSP%05d" % k,
                "hospital_city": c["city"], "hospital_state": c["state"],
                "hospital_pincode": c["pin_prefix"] + "%03d" % int(rng.integers(1, 1000)),
                "tier": t["tier"], "cost_mult": float(t["cost_mult"]),
                "popularity": float(t["popularity"] * rng.lognormal(0, hc["popularity_sigma"])),
            })
    h = pd.DataFrame(rows)
    if h["rohinicode"].duplicated().any():          # extremely unlikely; keep ids unique
        h["rohinicode"] = ["ROH%06d" % (100000 + i) for i in range(len(h))]
    return h


def pick_hospitals(rng, hospitals, cities_of_claims, same_city_share):
    """One hospital per claim: same city as the customer with prob same_city_share, else any city."""
    out = np.empty(len(cities_of_claims), dtype=int)
    by_city = {c: g for c, g in hospitals.groupby("hospital_city")}
    all_p = hospitals["popularity"].values / hospitals["popularity"].sum()
    for i, c in enumerate(cities_of_claims):
        if rng.random() < same_city_share and c in by_city:
            g = by_city[c]
            out[i] = rng.choice(g["hospital_id"].values, p=g["popularity"].values / g["popularity"].sum())
        else:
            out[i] = rng.choice(hospitals["hospital_id"].values, p=all_p)
    return out


def apply_hospital_fields(cfg, rng, claims, hospitals):
    """Write hospital columns onto claim rows with row-level fill rates and name variants."""
    hc = cfg["hospital"]
    h = hospitals.set_index("hospital_id")
    sub = h.loc[claims["_hospital_id"].values]
    n = len(claims)
    claims["hospital_name"] = [name_variant(rng, nm) if rng.random() < hc["name_variant_rate"] else nm
                               for nm in sub["hospital_name"].values]
    claims["hospital_code"] = np.where(rng.random(n) < hc["hospital_code_fill"], sub["hospital_code"].values, "")
    claims["rohinicode"] = np.where(rng.random(n) < hc["rohinicode_fill"], sub["rohinicode"].values, "")
    claims["hospital_city"] = sub["hospital_city"].values
    claims["hospital_state"] = sub["hospital_state"].values
    claims["hospital_pincode"] = np.where(rng.random(n) < hc["pincode_fill"], sub["hospital_pincode"].values, "")
    return claims
