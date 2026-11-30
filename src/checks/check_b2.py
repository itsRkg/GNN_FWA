"""B2 checks: cleaning examples, graph integrity, planted agent ego-graph + chain, hierarchy ambiguities.

    python -m src.checks.check_b2       (writes outputs/b2_graph_summary.txt)

Reads _planted_truth.json (allowed: src/checks only, bible rule 7).
"""
import json
import sys
import time

from src.clean.claim_id import parse_claim_id
from src.clean.hospital import assign_hospital_keys
from src.clean.pipeline import clean_all, load_processed, save_processed
from src.clean.text import normalise_hospital_name, normalise_name
from src.common import load_settings, load_yaml, path_for
from src.graph.build import build_graph, summary_counts
from src.graph.projections import add_agent_hospital
from src.graph.queries import ego_graph, hierarchy_ambiguities, sourcing_chain
import pickle
import pandas as pd


def clean_examples():
    r = []
    ok = lambda n, c: r.append((n, bool(c)))
    ok("parse 'C1009882'", parse_claim_id("C1009882") == {"claim_id": "C1009882", "base_digits": "1009882", "ext_no": 0,
                                                          "is_child": False, "parent_claim_id": "", "valid": True})
    ok("parse ' c1009882 '", parse_claim_id(" c1009882 ")["claim_id"] == "C1009882")
    p = parse_claim_id("1009882 / 3")
    ok("parse '1009882 / 3'", p["claim_id"] == "1009882/3" and p["parent_claim_id"] == "C1009882" and p["ext_no"] == 3)
    ok("parse 'C1009882/1'", parse_claim_id("C1009882/1")["parent_claim_id"] == "C1009882")
    ok("parse 'ABC' invalid", parse_claim_id("ABC")["valid"] is False)
    ok("normalise_name", normalise_name("  priya   prabhakar ") == "PRIYA PRABHAKAR")
    ok("hospital name variants collapse",
       len({normalise_hospital_name(x) for x in ["Rao Multispeciality Hospital", "rao multispeciality hosp.",
                                                  " RAO Multi Speciality Hospital Pvt Ltd "]}) == 1)
    df = pd.DataFrame({"rohinicode": ["ROH1", "", "", ""], "hospital_code": ["H1", "H1", "", ""],
                       "hospital_name": ["Rao Hospital", "x", "RAO HOSP.", "Unknown Clinic"],
                       "hospital_pincode": ["400001", "", "400001", "400002"]})
    k = assign_hospital_keys(df)
    ok("hospital key priority + resolution", list(k["hospital_key_method"]) == ["rohini", "via_code", "via_name", "name_only"]
       and list(k["hospital_key"][:3]) == ["ROH1"] * 3)
    return r


def run():
    settings = load_settings()
    res = clean_examples()
    ok = lambda n, c: res.append((n, bool(c)))
    lines = []

    # rebuild from scratch and time it (B2 done-when: < 1 minute)
    t0 = time.time()
    tables, report = clean_all(settings)
    save_processed(tables, settings)
    tables = load_processed(settings)
    G = build_graph(tables, load_yaml("config/graph_schema_v0.yaml"))
    add_agent_hospital(G, tables["claims"])
    secs = time.time() - t0
    with open(path_for(settings, "outputs", "graph"), "wb") as f:
        pickle.dump(G, f, protocol=4)
    ok("clean + build < 60 s (%.1f s)" % secs, secs < 60)

    nt, et = summary_counts(G)
    claims = [n for n, d in G.nodes(data=True) if d["ntype"] == "Claim"]
    need = ["UNDER_POLICY", "FOR_MEMBER", "AT_HOSPITAL", "HAS_DIAGNOSIS"]
    missing = 0
    for c in claims:
        types = {d["etype"] for _, _, d in G.out_edges(c, data=True)}
        missing += any(t not in types for t in need)
    ok("every claim has Policy, Member, Hospital, ICD edges", missing == 0)
    pols = tables["policies"].set_index("policy_number")["total_members"]
    bad = sum(1 for p, tm in pols.items()
              if sum(1 for _, _, d in G.out_edges("Policy:" + p, data=True) if d["etype"] == "COVERS") != tm)
    ok("COVERS degree = total_members", bad == 0)
    child = tables["claims"][tables["claims"]["is_child"]]
    ext = et.get("EXTENSION_OF", 0)
    ok("every EXTENSION_OF target exists or is flagged orphan", ext + int(child["orphan"].sum()) == len(child))
    ok("no edges skipped for missing nodes (except orphans)",
       sum(v for k, v in G.graph["skipped_edges"].items() if k != "EXTENSION_OF") == 0)

    truth = json.load(open(path_for(settings, "data_synthetic", "planted_truth"), encoding="utf-8"))
    agent = "SalesPerson:Agent|" + truth["agent_hospital_nexus"]["agent_code"]
    E = ego_graph(G, agent, hops=2)
    ent = pd.Series([d["ntype"] for _, d in E.nodes(data=True)]).value_counts()
    ok("planted agent 2-hop ego-graph has policies and claims", ent.get("Policy", 0) > 0 and ent.get("Claim", 0) > 0)
    pol = sorted(v for _, v, d in G.out_edges(agent, data=True) if d["etype"] == "SOURCED")[0]
    chain = sourcing_chain(G, pol)
    ok("sourcing chain walks to a Channel", chain[-1].startswith("Channel:"))
    amb = hierarchy_ambiguities(G)
    planted = sorted((a["role"], normalise_name(a["name"])) for a in truth["hierarchy_ambiguity"])
    found = sorted((a["role"], a["name"]) for a in amb)
    ok("hierarchy_ambiguities() = exactly the 2 planted names", found == planted)

    lines.append("B2 GRAPH SUMMARY (synthetic data)")
    lines.append("=" * 60)
    lines.append("clean + build: %.1f s | %d nodes, %d edges | schema v%s" % (
        secs, G.number_of_nodes(), G.number_of_edges(), G.graph["schema_version"]))
    lines.append("\nNodes by type:\n" + nt.to_string())
    lines.append("\nEdges by type:\n" + et.to_string())
    lines.append("\nCleaning report: %s" % report)
    lines.append("\nPlanted agent 2-hop ego-graph (%s): %d nodes -> %s" % (agent, E.number_of_nodes(), ent.to_dict()))
    lines.append("Sourcing chain of %s:\n  %s" % (pol, "\n  <- ".join(chain)))
    lines.append("\nHierarchy ambiguities: %s" % json.dumps(amb, indent=1))
    lines.append("\nCHECKS")
    for n, v in res:
        lines.append("  %-60s %s" % (n, "PASS" if v else "FAIL"))
    failed = [n for n, v in res if not v]
    lines.append("\n%d/%d checks passed" % (len(res) - len(failed), len(res)))
    text = "\n".join(lines)
    with open(path_for(settings, "outputs", "b2_summary"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)
    return not failed


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
