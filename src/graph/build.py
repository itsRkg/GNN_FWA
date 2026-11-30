"""Config-driven graph builder (D7): processed tables + config/graph_schema_v0.yaml -> nx.MultiDiGraph.

    python -m src.graph.build        (writes outputs/graph.pkl and outputs/b2_graph_summary.txt)

Node id = "<Type>:<key>" (e.g. Policy:P12345678); node attr `ntype`; edge attr `etype` (bible §4).
Nothing in this file names a specific column: everything comes from the YAML.
"""
import pickle
import time

import networkx as nx
import pandas as pd

from src.common import load_settings, load_yaml, path_for
from src.clean.pipeline import load_processed
from src.graph.projections import add_agent_hospital


def nid(ntype, key):
    return "%s:%s" % (ntype, key)


def _clean_value(v):
    if isinstance(v, pd.Timestamp):
        return v.strftime("%Y-%m-%d")
    if v is pd.NaT or (isinstance(v, float) and v != v):
        return None
    return v.item() if hasattr(v, "item") else v


def build_graph(tables, schema):
    G = nx.MultiDiGraph(schema_version=schema["version"])
    skipped = {}
    for ntype, spec in schema["nodes"].items():
        df = tables[spec["table"]]
        props = list((spec.get("properties") or {}).keys())
        d = df[df[spec["key"]].astype(str) != ""].drop_duplicates(spec["key"])
        recs = d[[spec["key"]] + props].to_dict("records")
        G.add_nodes_from((nid(ntype, r[spec["key"]]),
                          dict({"ntype": ntype, "key": r[spec["key"]]},
                               **{p: _clean_value(r[p]) for p in props})) for r in recs)
    for e in schema["edges"]:
        df = tables[e["table"]]
        (ft, fc), (tt, tc) = e["from"], e["to"]
        props = e.get("properties", [])
        d = df[(df[fc].astype(str) != "") & (df[tc].astype(str) != "")].drop_duplicates([fc, tc])
        n_skip = 0
        for r in d[[fc, tc] + props].to_dict("records"):
            u, v = nid(ft, r[fc]), nid(tt, r[tc])
            if u in G and v in G:
                G.add_edge(u, v, etype=e["type"], **{p: _clean_value(r[p]) for p in props})
            else:
                n_skip += 1                          # e.g. orphan child claim -> parent missing
        skipped[e["type"]] = n_skip
    G.graph["skipped_edges"] = skipped
    return G


def summary_counts(G):
    nt = pd.Series([d["ntype"] for _, d in G.nodes(data=True)]).value_counts()
    et = pd.Series([d["etype"] for _, _, d in G.edges(data=True)]).value_counts()
    return nt, et


def main():
    t0 = time.time()
    settings = load_settings()
    schema = load_yaml("config/graph_schema_v0.yaml")
    tables = load_processed(settings)
    G = build_graph(tables, schema)
    add_agent_hospital(G, tables["claims"])
    G.graph["build_seconds"] = round(time.time() - t0, 1)
    with open(path_for(settings, "outputs", "graph"), "wb") as f:
        pickle.dump(G, f, protocol=4)
    nt, et = summary_counts(G)
    print("graph built in %.1f s: %d nodes, %d edges" % (time.time() - t0, G.number_of_nodes(), G.number_of_edges()))
    print(nt.to_string())
    print(et.to_string())
    return G


def load_graph(settings=None):
    settings = settings or load_settings()
    with open(path_for(settings, "outputs", "graph"), "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    main()
