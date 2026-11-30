"""B3 validation: are the planted stories FOUND by the insight code? (the only B3 reader of the truth file)

    python -m src.checks.validate_planted     (writes outputs/b3_validation.txt)
"""
import json
import sys
from pathlib import Path

from src.common import load_settings, path_for, project_root
from src.clean.text import normalise_name
from src.insights.run import compute


def run():
    settings = load_settings()
    truth = json.load(open(path_for(settings, "data_synthetic", "planted_truth"), encoding="utf-8"))
    out, featured, t, G, cfg = compute(settings)
    res, lines = [], []
    ok = lambda n, c, info="": res.append((n, bool(c), info))

    lift = out["agent_hospital_lift"]
    el = lift[lift["eligible"]].reset_index(drop=True)
    ag = truth["agent_hospital_nexus"]["agent_code"]
    rank = el.index[el["agent_code"] == ag].min() + 1 if (el["agent_code"] == ag).any() else None
    ok("[1] planted agent in top 3 by shrunk lift (min volume)", rank is not None and rank <= 3, "rank %s" % rank)

    ex = truth["expensive_hospital"]
    cost = out["hospital_cost_index"]
    blk = cost[cost["icd_block"] == ex["icd_block"]].reset_index(drop=True)
    hk = ex["hospital"]["rohinicode"]
    r2 = blk.index[blk["hospital_key"] == hk].min() + 1 if (blk["hospital_key"] == hk).any() else None
    ok("[2] planted hospital in top 3 cost index for %s" % ex["icd_block"], r2 is not None and r2 <= 3, "rank %s" % r2)

    fl = out["claim_flags"].set_index("claim_id")
    nd = truth["non_disclosure"]["claim_ids"]
    share = fl.loc[nd, "f_non_disclosure"].mean()
    ok("[3] >= 80% of planted non-disclosure claims flagged", share >= 0.8, "%.0f%% flagged" % (100 * share))

    c = t["claims"]
    par = c[~c["is_child"]].copy()
    n_ext = c[c["is_child"]].groupby("parent_claim_id").size()
    last = c[c["is_child"]].sort_values("ext_no").groupby("parent_claim_id")["claimed_amount"].last()
    par["n_ext"] = par["claim_id"].map(n_ext).fillna(0)
    par["esc"] = par["claim_id"].map(last) / par["claimed_amount"]
    top10 = set(par.sort_values(["n_ext", "esc"], ascending=False).head(10)["claim_id"])
    planted = {e["parent_claim_id"] for e in truth["extension_chains"]["episodes"]}
    ok("[4] planted chains in the top 10 by (extensions, escalation)", planted <= top10, "%d/10" % len(planted & top10))

    amb = {(a["role"], a["name"]) for a in featured["hierarchy_ambiguities"]}
    want = {(a["role"], normalise_name(a["name"])) for a in truth["hierarchy_ambiguity"]}
    ok("[5] both ambiguous names found", amb == want, str(sorted(amb)))

    leaks = [str(p) for d in ("src/insights", "src/export", "app") for p in (project_root() / d).rglob("*.py")
             if "planted_truth" in p.read_text(encoding="utf-8")]
    ok("no insight/export/app code reads the truth file", not leaks, ", ".join(leaks))

    lines.append("B3 VALIDATION (planted stories found without the truth file)")
    lines.append("=" * 64)
    for n, v, info in res:
        lines.append("  %-62s %s  %s" % (n, "PASS" if v else "FAIL", info))
    failed = [n for n, v, _ in res if not v]
    lines.append("\n%d/%d checks passed" % (len(res) - len(failed), len(res)))
    text = "\n".join(lines)
    with open(path_for(settings, "outputs", "b3_validation"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)
    return not failed


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
