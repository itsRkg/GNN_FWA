"""Graph helpers: ego-graph, sourcing chain, hierarchy ambiguities (D15)."""
import networkx as nx


def ego_graph(G, node, hops=2, skip_etypes=("AGENT_HOSPITAL",)):
    """Everything within `hops` of `node`, ignoring direction (and projection edges by default)."""
    H = nx.MultiDiGraph()
    H.add_nodes_from(G.nodes(data=True))
    H.add_edges_from((u, v, k, d) for u, v, k, d in G.edges(keys=True, data=True) if d["etype"] not in skip_etypes)
    keep = nx.single_source_shortest_path_length(H.to_undirected(as_view=True), node, cutoff=hops)
    return G.subgraph(keep).copy()


def _out(G, n, etype):
    return [v for _, v, d in G.out_edges(n, data=True) if d["etype"] == etype]


def _in(G, n, etype):
    return [u for u, _, d in G.in_edges(n, data=True) if d["etype"] == etype]


def sourcing_chain(G, policy_node):
    """Policy -> seller (any SalesPerson) -> ... -> top person -> sub-channel -> channel. Node ids bottom-up.
    If a person has more than one boss (D15), the walk follows the first and the ambiguity shows elsewhere."""
    chain = [policy_node]
    sellers = _in(G, policy_node, "SOURCED")
    cur = sellers[0] if sellers else None
    seen = set()
    while cur and cur not in seen:
        chain.append(cur)
        seen.add(cur)
        bosses = _out(G, cur, "REPORTS_TO")
        if bosses:
            cur = sorted(bosses)[0]
        else:
            subs = _in(G, cur, "CONTAINS")
            if subs:
                chain.append(subs[0])
                chain.extend(_out(G, subs[0], "PART_OF"))
            cur = None
    return chain


def hierarchy_ambiguities(G):
    """SalesPersons with more than one REPORTS_TO out-edge = same (role, name) under several bosses (D15)."""
    out = []
    for n, d in G.nodes(data=True):
        if d.get("ntype") != "SalesPerson":
            continue
        bosses = sorted(_out(G, n, "REPORTS_TO"))
        if len(bosses) > 1:
            out.append({"node": n, "role": d.get("role"), "name": d.get("name"), "bosses": bosses})
    return out
