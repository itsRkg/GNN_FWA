"""B1 data-integrity checks on the three synthetic tables (does NOT read _planted_truth.json).

    python -m src.checks.check_b1_data
"""
import re
import sys

import pandas as pd

from src.common import load_settings, load_synthetic_config, path_for
from src.generate.claims import CLAIM_COLUMNS
from src.generate.policies import POLICY_MEMBER_COLUMNS, SOURCING_COLUMNS


def run():
    s, cfg = load_settings(), load_synthetic_config()
    read = lambda k: pd.read_csv(path_for(s, "data_synthetic", k), dtype=str, keep_default_na=False)
    pm, src, ct = read("policy_member_table"), read("sourcing_table"), read("claim_table")
    res = []
    ok = lambda name, cond: res.append((name, bool(cond)))

    ok("policy_member_table columns", list(pm.columns) == POLICY_MEMBER_COLUMNS)
    ok("sourcing_table columns", list(src.columns) == SOURCING_COLUMNS)
    ok("claim_table columns", list(ct.columns) == CLAIM_COLUMNS)
    ok("policy_number unique in sourcing_table", src["policy_number"].is_unique)
    ok("member_id unique", pm["member_id"].is_unique)
    ok("every member's policy is in sourcing_table", pm["policy_number"].isin(src["policy_number"]).all())
    cnt = pm.groupby("policy_number").size()
    tm = pm.groupby("policy_number")["total_members"].first().astype(int)
    ok("total_members = member rows per policy", (cnt == tm).all())
    ok("ped_flag is member-level 0/1 = chronic_indicator (A14)",
       pm["ped_flag"].isin(["0", "1"]).all() and (pm["ped_flag"] == pm["chronic_indicator"]).all())

    # claim ids (D13)
    ok("claim_id unique", ct["claim_id"].is_unique)
    is_child = ct["claim_id"].str.contains("/")
    ok("parent ids look like C + 7 digits", ct.loc[~is_child, "claim_id"].str.fullmatch(r"C\d{7}").all())
    ok("child ids look like <7 digits>/<n>", ct.loc[is_child, "claim_id"].str.fullmatch(r"\d{7}/\d+").all())
    parent_of = "C" + ct.loc[is_child, "claim_id"].str.split("/").str[0]
    ok("every child's parent exists", parent_of.isin(ct["claim_id"]).all())
    nums = ct.loc[is_child, "claim_id"].str.split("/").str[1].astype(int)
    gaps = nums.groupby(parent_of.values).apply(lambda x: sorted(x) != list(range(1, len(x) + 1))).sum()
    ok("some extension numbers skip (D13)", gaps > 0)

    # links and dates
    mem_pol = pm.set_index("member_id")["policy_number"]
    ok("claim member belongs to claim policy (A2)", (ct["member_id"].map(mem_pol) == ct["policy_number"]).all())
    d = lambda c: pd.to_datetime(ct[c].replace("", None))
    issue = pd.to_datetime(ct["policy_number"].map(src.set_index("policy_number")["policy_issue_date"]))
    win = cfg["window"]
    snap = pd.Timestamp(win["snapshot_date"])
    ok("doa >= issue_date", (d("doa") >= issue).all())
    ok("doa <= claims_until", (d("doa") <= pd.Timestamp(win["claims_until"])).all())
    ok("dod >= doa", (d("dod") >= d("doa")).all())
    ok("intimation <= snapshot", (d("claim_intimation_date") <= snap).all())
    for c in ["repudiation_date", "denial_date", "lastaction_date", "finalclosuredate_date"]:
        ok("%s <= snapshot" % c, (d(c).dropna() <= snap).all())
    claimed, incurred = ct["claimed_amount"].astype(float), ct["incurred_amount"].astype(float)
    ok("0 <= incurred <= claimed (A1)", ((incurred >= 0) & (incurred <= claimed)).all())
    rejected = (ct["repudiation_date"] != "") | (ct["denial_date"] != "")
    ok("incurred = 0 for repudiated/denied (A1)", (incurred[rejected] == 0).all())

    # ICD format (D22)
    ok("icd_level2 = 4 chars, no dot", ct["icd_level2"].str.fullmatch(r"[A-Z]\d{3}").all())
    ok("icd_level1 = 3 chars", ct["icd_level1"].str.fullmatch(r"[A-Z]\d{2}").all())
    ok("icd_level2 starts with icd_level1", (ct["icd_level2"].str[:3] == ct["icd_level1"]).all())
    ok("icd_block looks like A00-A09", ct["icd_block"].str.fullmatch(r"[A-Z]\d{2}-[A-Z]\d{2}").all())
    age = ct["patient_age"].astype(int)
    ok("patient_age in 0-90", age.between(0, 90).all())

    width = max(len(n) for n, _ in res)
    for n, v in res:
        print("  %-*s %s" % (width, n, "PASS" if v else "FAIL"))
    failed = [n for n, v in res if not v]
    print("\n%d/%d checks passed" % (len(res) - len(failed), len(res)))
    return not failed


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
