"""Task 3: sourcing hierarchy + intermediaries.

Agency (A4):  ZM -> RM -> AM -> BM (branch) -> SM (current_rm_name) -> agent
Bank (D23):   RM (as RSM) -> AM (as ASM) -> SM (current_rm_name) -> agent   (no ZM, no BM)

Output: one row per intermediary (agent) carrying every sourcing column that is fixed for that agent,
plus two internal helper columns (_city, _weight) that are NOT written to the CSVs.

Person names come from Faker (en_IN) and are unique across the whole hierarchy, so the only
(role, name) collisions in the data are the planted ones (scenario 5, D15).
"""
import numpy as np
import pandas as pd
from faker import Faker


class NamePool:
    """Unique person names from Faker en_IN (first + last name, no titles)."""

    def __init__(self, seed):
        self.fake = Faker("en_IN")
        self.fake.seed_instance(seed)
        self.used = set()

    def name(self):
        for _ in range(1000):
            n = "%s %s" % (self.fake.first_name(), self.fake.last_name())
            if n not in self.used:
                self.used.add(n)
                return n
        raise RuntimeError("Faker name space exhausted")


class CodePool:
    """Unique made-up codes like E123456 (A6: real id formats unknown)."""

    def __init__(self, rng, prefix, digits):
        self.rng, self.prefix, self.digits, self.used = rng, prefix, digits, set()

    def code(self):
        lo, hi = 10 ** (self.digits - 1), 10 ** self.digits
        while True:
            c = "%s%0*d" % (self.prefix, self.digits, int(self.rng.integers(lo, hi)))
            if c not in self.used:
                self.used.add(c)
                return c


def _largest_remainder(total, weights):
    w = np.asarray(weights, dtype=float)
    raw = total * w / w.sum()
    out = np.floor(raw).astype(int)
    for i in np.argsort(-(raw - out))[: total - out.sum()]:
        out[i] += 1
    return out


def _spread_agents(rng, n_agents, n_teams):
    """Every SM team gets at least one agent; the rest are spread at random."""
    counts = np.ones(n_teams, dtype=int)
    extra = n_agents - n_teams
    if extra > 0:
        counts += rng.multinomial(extra, np.ones(n_teams) / n_teams)
    return counts


def build_intermediaries(cfg, rng, seed):
    names = NamePool(seed)
    emp = CodePool(rng, "E", 6)
    agent_codes = CodePool(rng, "AG", 6)
    adv_codes = CodePool(rng, "ADV", 6)
    cities = pd.DataFrame(cfg["cities"])
    h = cfg["hierarchy"]
    sm_teams = []   # one dict per SM team with all columns above the agent

    # ---------------- Agency
    a = h["agency"]
    zone_w = cities.groupby("zone")["weight"].sum().sort_index()
    branches_per_zone = _largest_remainder(a["n_branches"], zone_w.values)
    branch_no = 0
    for zone, n_br in zip(zone_w.index, branches_per_zone):
        zc = cities[cities["zone"] == zone]
        br_cities = sorted(rng.choice(zc["city"].values, size=n_br, p=(zc["weight"] / zc["weight"].sum()).values))
        zm = names.name()
        am_chunks = [br_cities[i:i + a["branches_per_am"]] for i in range(0, n_br, a["branches_per_am"])]
        rm = None
        for am_i, chunk in enumerate(am_chunks):
            if am_i % a["ams_per_rm"] == 0:
                rm = names.name()
            am, am_code = names.name(), emp.code()
            for city in chunk:
                branch_no += 1
                bm = names.name()
                branch_name = "%s Branch %02d" % (city, branch_no)
                branch_code = "BR%04d" % branch_no
                for _ in range(a["sms_per_branch"]):
                    sm_teams.append({
                        "new_channel": "Agency", "sub_channel": "Agency",
                        "zonal_manager": zm, "regional_manager": rm,
                        "area_manager": am, "area_manager_code": am_code,
                        "branch_manager": bm, "branch_name": branch_name, "branch_code": branch_code,
                        "current_rm_name": names.name(), "current_rm_code": emp.code(),
                        "_city": city,
                    })
    agency_teams = [t for t in sm_teams if t["new_channel"] == "Agency"]
    for t, n in zip(agency_teams, _spread_agents(rng, a["n_agents"], len(agency_teams))):
        t["_n_agents"] = int(n)

    # ---------------- Bank channels
    ch_map = {c["sub_channel"]: c["new_channel"] for c in cfg["channels"]}
    city_p = (cities["weight"] / cities["weight"].sum()).values
    for sub, b in h["bank"].items():
        teams = []
        for _ in range(b["n_rm"]):
            rm = names.name()
            for _ in range(b["ams_per_rm"]):
                am, am_code = names.name(), emp.code()
                city = rng.choice(cities["city"].values, p=city_p)
                for _ in range(b["sms_per_am"]):
                    teams.append({
                        "new_channel": ch_map[sub], "sub_channel": sub,
                        "zonal_manager": "", "regional_manager": rm,
                        "area_manager": am, "area_manager_code": am_code,
                        "branch_manager": "", "branch_name": "", "branch_code": "",   # A9
                        "current_rm_name": names.name(), "current_rm_code": emp.code(),
                        "_city": city,
                    })
        for t, n in zip(teams, _spread_agents(rng, b["n_agents"], len(teams))):
            t["_n_agents"] = int(n)
        sm_teams.extend(teams)

    # ---------------- Supervisors (A4: one per SM team, kept as an Intermediary property)
    for t in sm_teams:
        t["current_supervisor_name"] = names.name()
        t["current_supervisor_code"] = emp.code()

    # ---------------- Partners (A10)
    p = h["agency_partner"]
    partners = [("AP%04d" % (i + 1), names.fake.company()) for i in range(p["n_partners"])]

    # ---------------- Agents
    fls_vals, fls_p = list(h["fls_name"].keys()), list(h["fls_name"].values())
    rows = []
    for t in sm_teams:
        for _ in range(t["_n_agents"]):
            r = {k: v for k, v in t.items() if k != "_n_agents"}
            r["agent_code"] = agent_codes.code()
            r["agent_name"] = names.name()
            r["advisor_code"] = adv_codes.code() if rng.random() < h["advisor_code_fill"] else ""
            r["fls_name"] = rng.choice(fls_vals, p=fls_p)
            if r["new_channel"] == "Agency" and rng.random() < p["fill_share_agency"]:
                code, pname = partners[int(rng.integers(len(partners)))]
            else:
                code, pname = "", ""
            r["agency_partner_code"], r["agency_partner_name"] = code, pname
            r["_weight"] = float(rng.lognormal(0.0, h["agent_productivity_sigma"]))
            rows.append(r)
    df = pd.DataFrame(rows)
    df["business_category"] = df["sub_channel"]   # A13
    return df
