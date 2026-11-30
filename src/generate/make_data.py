"""Block B1 entry point.

    python -m src.generate.make_data          (run from the project root)

Writes:
    data/reference/icd_master.csv
    data/synthetic/policy_member_table.csv, sourcing_table.csv, claim_table.csv, _planted_truth.json
    outputs/b1_sanity.txt
Same seed -> identical files on every run.
"""
import json
import time

import numpy as np
import pandas as pd

from src.common import load_settings, load_synthetic_config, path_for
from src.generate import claims as C
from src.generate import scenarios as S
from src.generate.hierarchy import build_intermediaries
from src.generate.hospitals import build_hospitals
from src.generate.icd_master import build_icd_master
from src.generate.policies import make_policies, new_code_pools, to_tables
from src.generate.sanity import build_report


def main():
    t0 = time.time()
    settings, cfg = load_settings(), load_synthetic_config()
    seed = int(settings["seed"])
    rng = np.random.default_rng(seed)
    pl = cfg["planted"]

    # 2. ICD master
    icd = build_icd_master(cfg)
    # 3. hierarchy + intermediaries, then scenario 5 (renames inside the hierarchy)
    inter = build_intermediaries(cfg, rng, seed)
    inter, truth_amb = S.plant_hierarchy_ambiguity(cfg, rng, inter)
    # 4. policies + members
    policy_codes, member_codes = new_code_pools(rng)
    n_extra = pl["agent_hospital_nexus"]["extra_fresh_policies"]
    pol, mem = make_policies(cfg, rng, inter, cfg["sizes"]["n_policies"] - n_extra, policy_codes, member_codes)
    nexus_agent = S.pick_nexus_agent(cfg, rng, inter, pol)
    pol2, mem2 = make_policies(cfg, rng, inter, n_extra, policy_codes, member_codes,
                               forced_agent_code=nexus_agent,
                               forced_business_type=pl["agent_hospital_nexus"]["business_type"])
    pol = pd.concat([pol, pol2], ignore_index=True)
    mem = pd.concat([mem, mem2], ignore_index=True)
    # 5. hospitals
    hospitals = build_hospitals(cfg, rng, seed)
    # 6. background parent claims (planted parents are added on top)
    members = C.member_frame(cfg, pol, mem).reset_index(drop=True)
    claim_codes = C.new_claim_code_pool(rng)
    n_bg = (cfg["sizes"]["n_parent_claims"] - pl["agent_hospital_nexus"]["n_claims"]
            - pl["non_disclosure"]["n_claims"] - pl["expensive_hospital"]["min_cell_claims"] // 2)
    bg = C.background_parent_claims(cfg, rng, members, icd, hospitals, n_bg, claim_codes)
    # 7. planted scenarios 1-3 (parent claims)
    nexus, truth_nexus = S.plant_nexus_claims(cfg, rng, nexus_agent, members, bg, icd, hospitals, claim_codes)
    nondisc, truth_nd = S.plant_non_disclosure(cfg, rng, members, icd, hospitals, claim_codes, nexus_agent)
    parents = pd.concat([bg, nexus, nondisc], ignore_index=True)
    parents, truth_exp = S.plant_expensive_hospital(cfg, rng, parents, members, icd, hospitals, claim_codes,
                                                    truth_nexus["city"], truth_nexus["_hospital_id"])
    # 7.4 planted chains, then 6. background extensions on the remaining parents
    chains, truth_chains = S.plant_extension_chains(cfg, rng, parents, icd, exclude_ids=[])
    chain_parents = [e["parent_claim_id"] for e in truth_chains["episodes"]]
    eligible = parents[parents["_tag"].isin(["bg", "expensive_repriced"])
                       & ~parents["claim_id"].isin(chain_parents)]
    bg_ext = C.background_extensions(cfg, rng, eligible, icd, cfg["sizes"]["n_extension_claims"] - len(chains))
    bg_ext["_tag"] = "bg_ext"
    claims_int = pd.concat([parents, chains, bg_ext], ignore_index=True)
    claim_table, claims_int = C.finalise_claims(cfg, rng, claims_int, icd, hospitals)

    # write tables
    policy_member_table, sourcing_table = to_tables(pol, mem)
    out = {
        "policy_member_table": policy_member_table,
        "sourcing_table": sourcing_table,
        "claim_table": claim_table,
    }
    for key, df in out.items():
        df.to_csv(path_for(settings, "data_synthetic", key), index=False)
    icd_out = icd[[c for c in icd.columns if c.startswith("icd_")] + ["chronic_family"]]
    icd_out.to_csv(path_for(settings, "data_reference", "icd_master"), index=False)

    truth = {
        "_note": "Planted ground truth. Read ONLY by src/checks (bible rule 7).",
        "_seed": seed,
        "agent_hospital_nexus": dict(truth_nexus, extra_policy_numbers=pol2["policy_number"].tolist()),
        "expensive_hospital": truth_exp,
        "non_disclosure": truth_nd,
        "extension_chains": truth_chains,
        "hierarchy_ambiguity": truth_amb,
    }
    with open(path_for(settings, "data_synthetic", "planted_truth"), "w", encoding="utf-8") as f:
        json.dump(truth, f, indent=2, default=str)

    # 8. sanity report
    report = build_report(cfg, policy_member_table, sourcing_table, claim_table, claims_int, hospitals, inter,
                          truth, time.time() - t0)
    with open(path_for(settings, "outputs", "b1_sanity"), "w", encoding="utf-8") as f:
        f.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
