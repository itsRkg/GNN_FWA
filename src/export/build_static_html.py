"""B4: one self-contained, offline HTML file for the meeting (office laptop: HTML only, no internet).

    python -m src.export.build_static_html        (writes outputs/demo_static.html)

- Plotly JS embedded ONCE, inline. pyvis graphs with cdn_resources="in_line", wrapped in iframe srcdoc;
  pyvis' Bootstrap CDN links are stripped. The build fails if any external script/style link remains.
- Reads only B3 outputs (outputs/tables, outputs/insights.json), processed tables and the graph.
- Every section carries a "synthetic data" banner. Wording: review signals, never accusations.
"""
import html
import json
import re

import pandas as pd
import plotly.graph_objects as go
from pyvis.network import Network

from src.clean.pipeline import load_processed
from src.common import load_settings, load_yaml, path_for, project_root
from src.graph.build import load_graph

BANNER = '<div class="banner">SYNTHETIC DATA: real column names, made-up values. Numbers illustrate the method, not our portfolio.</div>'
COLORS = {"Policy": "#4C78A8", "Claim": "#F58518", "Hospital": "#E45756", "Agent": "#54A24B",
          "SalesPerson": "#72B7B2", "Member": "#B279A2", "ICD": "#9D755D", "Branch": "#BAB0AC",
          "Channel": "#333333", "SubChannel": "#666666"}


# ---------------------------------------------------------------- small helpers
def esc(x):
    return html.escape("" if x is None else str(x))


def table_html(df, max_rows=None, fmt=None):
    df = df.head(max_rows) if max_rows else df
    fmt = fmt or {}
    head = "".join("<th>%s</th>" % esc(c) for c in df.columns)
    body = []
    for r in df.to_dict("records"):
        cells = []
        for c in df.columns:
            v = r[c]
            if c in fmt and v == v and v is not None:
                v = fmt[c](v)
            elif isinstance(v, float):
                v = "" if v != v else ("%.1f" % v if abs(v) < 1000 else f"{v:,.0f}")
            elif isinstance(v, int) and not isinstance(v, bool):
                v = f"{v:,}"
            cells.append("<td>%s</td>" % esc(v))
        body.append("<tr>%s</tr>" % "".join(cells))
    return '<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (head, "".join(body))


def kv_html(d):
    return '<table class="kv">%s</table>' % "".join(
        "<tr><th>%s</th><td>%s</td></tr>" % (esc(k), esc(v)) for k, v in d.items())


def lakh(x):
    return "Rs %.2f L" % (float(x) / 1e5)


def pyvis_iframe(net, height):
    h = net.generate_html()
    h = re.sub(r'<link[^>]+href="https?://[^"]+"[^>]*>', "", h)
    h = re.sub(r'<script[^>]+src="https?://[^"]+"[^>]*>\s*</script>', "", h)
    return '<iframe class="graph" style="height:%dpx" srcdoc="%s"></iframe>' % (height + 20, html.escape(h, quote=True))


def md_table(path, heading):
    """First markdown table after `heading` in a doc (docs stay the single source for roadmap / growth tables)."""
    lines = open(path, encoding="utf-8").read().split(heading, 1)[1].splitlines()[1:]
    start = next(i for i, l in enumerate(lines) if l.startswith("|"))
    rows = []
    for l in lines[start:]:
        if not l.startswith("|"):
            break
        rows.append([c.strip().replace("**", "") for c in l.strip().strip("|").split("|")])
    return pd.DataFrame(rows[2:], columns=rows[0])


def numbered_list(path, heading):
    text = open(path, encoding="utf-8").read()
    block = text[text.index(heading):].splitlines()[1:]
    items = []
    for l in block:
        if l.startswith("## "):
            break
        m = re.match(r"\d+\.\s+(.*)", l)
        if m:
            items.append(m.group(1))
    return items


# ---------------------------------------------------------------- figures
def fig_bar(df, x, y, title, highlight=None, hline=None, ytitle=""):
    colors = ["#E45756" if (highlight is not None and v == highlight) else "#4C78A8" for v in df[x]]
    fig = go.Figure(go.Bar(x=df[x], y=df[y], marker_color=colors, text=df[y].map(lambda v: "%.2f" % v), textposition="outside"))
    if hline is not None:
        fig.add_hline(y=hline, line_dash="dash", annotation_text="city peers' median", annotation_position="top left")
    fig.update_layout(title=title, height=420, margin=dict(t=50, l=40, r=10, b=120), yaxis_title=ytitle)
    return fig


# ---------------------------------------------------------------- graphs (pyvis)
def schema_graph(G, schema):
    nt = pd.Series([d["ntype"] for _, d in G.nodes(data=True)]).value_counts()
    et = pd.Series([d["etype"] for _, _, d in G.edges(data=True)]).value_counts()
    net = Network(height="460px", width="100%", directed=True, cdn_resources="in_line")
    for t, n in nt.items():
        net.add_node(t, label="%s\n%s" % (t, f"{n:,}"), color=COLORS.get(t, "#999"), shape="box",
                     font={"color": "white"})
    for e in schema["edges"]:
        net.add_edge(e["from"][0], e["to"][0], label="%s (%s)" % (e["type"], f"{et.get(e['type'], 0):,}"),
                     font={"size": 10}, arrows="to")
    net.add_edge("SalesPerson", "Hospital", label="AGENT_HOSPITAL (%s, derived)" % f"{et.get('AGENT_HOSPITAL', 0):,}",
                 dashes=True, arrows="to", font={"size": 10})
    # floating layout (B6 #9 kept), but settle first and zoom to fit so the picture opens centred
    net.set_options('{"physics":{"barnesHut":{"springLength":170,"gravitationalConstant":-6000,"centralGravity":0.4,'
                    '"avoidOverlap":0.5},"stabilization":{"enabled":true,"iterations":600,"fit":true}}}')
    return pyvis_iframe(net, 460)


def agent_graph(G, t, agent_code, top_hospital_key):
    """Agent -> policies -> claims -> hospitals (members left out to keep it readable)."""
    net = Network(height="520px", width="100%", directed=True, cdn_resources="in_line")
    a = "SalesPerson:Agent|" + agent_code
    net.add_node(a, label="Agent " + agent_code, color=COLORS["Agent"], size=30)
    c = t["claims"]
    pol = t["policies"][t["policies"]["agent_code"] == agent_code]
    for p in pol["policy_number"]:
        net.add_node(p, label=" ", title="Policy " + p, color=COLORS["Policy"], size=8)
        net.add_edge(a, p)
    cl = c[c["policy_number"].isin(pol["policy_number"]) & ~c["is_child"]]
    hs = t["hospitals"].set_index("hospital_key")
    for h, n in cl["hospital_key"].value_counts().items():
        name = hs.loc[h, "hospital_name"] if h in hs.index else h
        net.add_node(h, label="%s (%d)" % (name, n), color=COLORS["Hospital"] if h == top_hospital_key else "#F2A0A0",
                     size=10 + 2 * n, title="%s, %d claims" % (name, n))
    for r in cl.to_dict("records"):
        early = r["days_since_inception"] <= 90
        net.add_node(r["claim_id"], label=" ", size=7, color="#D62728" if early else COLORS["Claim"],
                     title="%s | day %d after issue | %s" % (r["claim_id"], r["days_since_inception"], lakh(r["claimed_amount"])))
        net.add_edge(r["policy_number"], r["claim_id"])
        net.add_edge(r["claim_id"], r["hospital_key"])
    return pyvis_iframe(net, 520)


# ---------------------------------------------------------------- cards
def claim_card(c):
    d = {"Claim": c["claim_id"], "Policy / type": "%s / %s (issued %s)" % (c["policy_number"], c["business_type"], c["issue_date"]),
         "Admitted / discharged": "%s / %s (day %d after issue)" % (c["doa"], c["dod"], c["days_since_issue"]),
         "Diagnosis": c["icd"], "Stay": "%d days (block median %.0f)" % (c["los_days"], c["block_median_los"]),
         "Claimed": "%s (%d%% of city median for this diagnosis block, %s)" % (lakh(c["claimed_amount"]), c["cost_vs_city %"], lakh(c["city_block_median"])),
         "Hospital": c["hospital"] + ("" if c["hospital_cost_index_for_block"] is None else
                                      " (cost index %.2fx for this block)" % c["hospital_cost_index_for_block"]),
         "Member declared at issue": ", ".join("%s=%d" % (k.replace("_indicator", "").replace("ped_flag", "PED"), v)
                                               for k, v in c["member_declared"].items()),
         "Patient age / earlier claims": "%d / %d" % (c["patient_age"], c["earlier_claims_of_member"]),
         "Episode": " -> ".join("%s %s" % (e["claim_id"], lakh(e["claimed"])) for e in c["episode"]),
         "Sourcing chain": " -> ".join(c["sourcing_chain"])}
    sig = "".join('<span class="sig">%s</span>' % esc(s) for s in c["signals"]) or '<span class="ok">No review signal</span>'
    return '<div class="card"><h4>Claim %s <small>signal score %d</small></h4>%s<div>%s</div></div>' % (
        esc(c["claim_id"]), c["signal_score"], kv_html(d), sig)


# ---------------------------------------------------------------- page
CSS = """
body{font-family:Segoe UI,Arial,sans-serif;margin:0;color:#222;background:#f6f7f9}
header{background:#1f3b57;color:#fff;padding:14px 24px}header h1{margin:0;font-size:22px}header p{margin:4px 0 0;opacity:.85}
nav{display:flex;flex-wrap:wrap;gap:4px;padding:8px 16px;background:#e9edf2;position:sticky;top:0;z-index:5}
nav button{border:0;background:#fff;padding:7px 12px;border-radius:4px;cursor:pointer;font-size:13px}
nav button.active{background:#1f3b57;color:#fff}
section{display:none;padding:16px 24px;max-width:1250px;margin:auto}section.active{display:block}
h2{color:#1f3b57;margin-top:6px}.banner{background:#fff3cd;border:1px solid #e0c36c;padding:6px 10px;font-size:12px;margin-bottom:10px}
.tw{overflow-x:auto}table{border-collapse:collapse;font-size:12.5px;background:#fff;margin:6px 0 14px}
th,td{border:1px solid #dde;padding:4px 7px;text-align:left;vertical-align:top}th{background:#eef2f6}
table.kv th{width:210px}.card{background:#fff;border:1px solid #ccd;border-radius:6px;padding:10px 14px;margin:10px 0}
.card h4{margin:2px 0 8px}.card small{color:#777;font-weight:normal}
.sig{display:inline-block;background:#fde2e1;color:#9b1c1c;border-radius:10px;padding:2px 9px;margin:2px;font-size:12px}
.ok{display:inline-block;background:#e3f4e1;color:#256029;border-radius:10px;padding:2px 9px;font-size:12px}
.kpis{display:flex;flex-wrap:wrap;gap:10px;margin:8px 0 14px}.kpi{background:#fff;border:1px solid #ccd;border-radius:6px;padding:8px 12px;min-width:130px}
.kpi b{display:block;font-size:20px;color:#1f3b57}.kpi span{font-size:12px;color:#555}
iframe.graph{width:100%;border:1px solid #ccd;background:#fff}.note{font-size:13px;color:#444}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}@media(max-width:900px){.two{grid-template-columns:1fr}}
footer{text-align:center;font-size:12px;color:#777;padding:16px}
"""
JS = """
function show(id){document.querySelectorAll('section').forEach(s=>s.classList.toggle('active',s.id===id));
document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.t===id));
document.querySelectorAll('#'+id+' .js-plotly-plot').forEach(p=>{if(window.Plotly)Plotly.Plots.resize(p)});
document.querySelectorAll('#'+id+' iframe').forEach(f=>{try{const n=f.contentWindow.network;n.redraw();n.fit()}catch(e){}});
window.scrollTo(0,0)}
"""


def build(settings=None):
    settings = settings or load_settings()
    out_dir = path_for(settings, "output_tables")
    T = {p.stem: pd.read_csv(p) for p in out_dir.glob("*.csv")}
    F = json.load(open(path_for(settings, "outputs") / "insights.json", encoding="utf-8"))
    t = load_processed(settings)
    G = load_graph(settings)
    schema = load_yaml("config/graph_schema_v0.yaml")
    raw = {k: pd.read_csv(path_for(settings, "data_" + settings.get("source", "synthetic"), k), dtype=str,
                          keep_default_na=False, nrows=5)
           for k in ["policy_member_table", "sourcing_table", "claim_table"]}
    first_plot = [True]

    def plot(fig):
        h = fig.to_html(full_html=False, include_plotlyjs=first_plot[0], config={"displaylogo": False})
        first_plot[0] = False
        return h

    k = dict(zip(T["kpis"]["metric"], T["kpis"]["value"]))
    icfg = load_yaml("config/insights.yaml")
    kp = "".join('<div class="kpi"><b>%s</b><span>%s</span></div>' % (esc(v), m) for m, v in [
        ("policies", f"{int(float(k['Policies'])):,}"), ("members", f"{int(float(k['Members covered'])):,}"),
        ("premium", "Rs %s cr" % k["Premium (Rs crore)"]),
        ("number of claims<br><small>+%s extension claims on the same hospital stays</small>" % f"{int(float(k['Extension claims'])):,}",
         f"{int(float(k['Number of claims'])):,}"),
        ("loss ratio", "%s%%" % k["Loss ratio %"]),
        ("rejected of decided", "%s%%" % k["Rejected (repudiated + denied) % of decided"])])
    S = []

    # 1 Problem (+ sub-channel table, moved here when the treemap tab was removed: B6 #10)
    prev = "".join("<h3>%s <small>(%s rows in full)</small></h3>%s" % (
        n, {"policy_member_table": f"{len(t['members']):,}", "sourcing_table": f"{len(t['policies']):,}",
            "claim_table": f"{len(t['claims']):,}"}[n], table_html(df.iloc[:, :12]))
        for n, df in raw.items())
    S.append(("problem", "1. The problem", """<p>Today the three tables live apart: <b>who sold the policy</b> (sourcing),
<b>who is covered and what they declared</b> (policy-member) and <b>what was claimed, where and for what</b> (claims).
Many FWA patterns only show up <b>across</b> these tables: an agent whose new-business policies claim early at one hospital, a
hospital that charges far more than its city peers, a chronic diagnosis right after an undeclared policy start.</p>
<div class="kpis">%s</div><p class="note">Loss ratio = incurred claims / written premium.</p>%s
<h3>Early claim rate by business type</h3><p class="note">Share of claims admitted within 30 / 90 / 180 days of the policy start.</p>%s
<h3>By sub-channel</h3>%s""" % (kp, prev, table_html(T["ecr_by_business_type"]), table_html(T["channel_summary"]))))

    # 2 Graph
    g = F["graph"]
    S.append(("graph", "2. One connected graph", """<p>We connect the three tables into one graph: <b>things</b>
(policy, member, sales person incl. agents, branch, hospital, ICD code) are nodes; <b>relationships</b> (sold, covers, claimed
at, diagnosed with, reports to, extension of) are edges. Nothing exotic: only our own data, linked. The graph is generated from a
config file, so a new column is one line plus a rebuild.</p>
<p><b>%s nodes, %s edges.</b> Drag the boxes; numbers are counts.</p>%s""" % (f"{g['nodes']:,}", f"{g['edges']:,}", schema_graph(G, schema))))

    # 3 Agent story
    a, ah = F["agent"], F["agent_hospital"]
    lift = T["agent_hospital_lift"]
    lift = lift[lift["eligible"]].head(10).merge(t["hospitals"][["hospital_key", "hospital_name"]], on="hospital_key")
    lift = lift[["agent_code", "hospital_name", "hospital_city", "n_pair", "n_agent_city", "agent_share %", "city_share %",
                 "lift", "lift_shrunk"]]
    # B6 #13: one illustration row: a small seller whose 5 claims all went to one hospital with a 5% city share
    ill = pd.DataFrame([{"agent_code": "ILLUSTRATION (not data): small seller", "hospital_name": "any hospital",
                         "hospital_city": "-", "n_pair": 5, "n_agent_city": 5, "agent_share %": 100.0, "city_share %": 5.0,
                         "lift": 20.0, "lift_shrunk": round((5 + 1) / (5 * 0.05 + 1), 2)}])
    lift = pd.concat([lift, ill], ignore_index=True).sort_values("lift_shrunk", ascending=False)
    lift = lift.rename(columns={"agent_code": "Seller (agent code)", "hospital_name": "Hospital", "hospital_city": "City",
                                "n_pair": "Claims at this hospital", "n_agent_city": "Seller's claims in city",
                                "agent_share %": "Seller's share %", "city_share %": "City's share %", "lift": "Lift",
                                "lift_shrunk": "Lift (adjusted for small numbers)"})
    S.append(("agent", "3. Agent story (found by a simple ratio, no model)", """<p>Ranking every seller-hospital pair by
<b>lift</b> = (share of the seller's claims at the hospital) / (share of the whole city's claims at that hospital) puts this agent
at the top. Their new-business policies claim early, and mostly at one hospital.</p><div class="two"><div>%s</div><div>
<p class="note">Agent (green) -> policies (blue) -> claims (red = within 90 days of issue) -> hospitals (size = claims).</p>%s</div></div>
<h3>Top seller-hospital pairs by adjusted lift (at least 10 seller claims in the city and 5 at the hospital)</h3>%s
<p class="note">Adjusted lift = (claims at the hospital + 1) / (expected claims + 1), where expected = seller's claims in the city x the
city's share. The illustration row shows why we rank by it: 5 out of 5 claims gives a raw lift of 20x, but the adjusted value (4.8)
stays below the top agent, whose pattern rests on 16 claims.</p>""" % (
        kv_html({"Agent": "%s (%s)" % (a["agent_code"], a["agent_name"]), "Channel / branch": "%s / %s" % (a["sub_channel"], a["branch"]),
                 "Policies (new business)": "%d (%d)" % (a["policies"], a["new_business_policies"]), "Premium": lakh(a["premium"]),
                 "Claims / LR": "%d / %s%%" % (a["claims"], a["LR %"]),
                 "New business early claim rate": "%s%% vs %s%% (%s)" % (a["nb_early_claim_rate"], a["peer_nb_early_claim_rate"],
                                                                       a["peer_group"]),
                 "Top hospital": "%s: %d of %d city claims (%.0f%%) vs %.1f%% city share -> lift %.1fx" % (
                     a["top_hospitals"][0]["hospital"], ah["n_pair"], ah["n_agent_city"], ah["agent_share %"],
                     ah["city_share %"], ah["lift"]),
                 "Sourcing chain (agent up to channel)": " -> ".join(F["agent_chain"][1:])}),
        agent_graph(G, t, a["agent_code"], ah["hospital_key"]), table_html(lift))))

    # 4 Claim 360
    fs = T["flag_summary"].copy()
    fs["rule"] = fs["flag"].map(icfg["flag_rules"])
    fs = fs.rename(columns={"signal": "Signal", "rule": "Exact rule", "claims": "Claims", "share of claims %": "Share of claims %"})
    n_q = int((T["claim_flags"]["signal_score"] > 0).sum())
    S.append(("claim", "4. Claim 360", """<p>What an investigator would see in 20 seconds when a claim arrives. Six simple
<b>review signals</b> (rules, no model) are counted into a signal score. %s of %s claims (%.1f%%) trip at least one signal.</p>
%s%s<h3>Examples</h3>%s""" % (f"{n_q:,}", f"{len(T['claim_flags']):,}", 100 * n_q / len(T["claim_flags"]),
                               table_html(fs[["Signal", "Exact rule", "Claims", "Share of claims %"]]),
                               '<p class="note">Signal score distribution: %s</p>' % ", ".join(
                                   "%d signal(s): %s claims" % (r["signal_score"], f"{r['claims']:,}")
                                   for r in T["signal_score_distribution"].to_dict("records")),
                               "".join(claim_card(c) for c in F["claims"]))))

    # 5 Hospital 360
    h, hc = F["hospital"], F["hospital_cell"]
    p = t["claims"][~t["claims"]["is_child"]]
    cell = p[(p["hospital_city"] == hc["hospital_city"]) & (p["icd_block"] == hc["icd_block"])]
    bars = cell.groupby("hospital_key").agg(claims=("claim_id", "size"), median=("claimed_amount", "median")).reset_index()
    bars = bars[bars["claims"] >= 3].merge(t["hospitals"][["hospital_key", "hospital_name"]], on="hospital_key")
    bars["median_lakh"] = bars["median"] / 1e5
    bars = bars.sort_values("median_lakh", ascending=False)
    ci = T["hospital_cost_index"]
    S.append(("hospital", "5. Hospital 360", """<p>For each diagnosis block we compare a hospital's median claimed amount with
the other hospitals in the same city (<b>cost index</b>; only hospital-block cells with at least 10 claims).</p>
<div class="two"><div>%s</div><div>%s</div></div><h3>Highest cost indices in the book</h3>%s""" % (
        plot(fig_bar(bars, "hospital_name", "median_lakh", "Median claimed, %s, %s (hospitals with >= 3 claims)" % (
            hc["icd_block"], hc["hospital_city"]), highlight=h["name"], hline=hc["peer_median_claimed"] / 1e5,
            ytitle="Rs lakh")),
        kv_html({"Hospital": "%s (%s)" % (h["name"], h["city"]), "ROHINI": h["rohinicode"], "Claims": h["claims"],
                 "Cost index, %s" % hc["icd_block"]: "%.2fx (median %s vs peers %s; n=%d vs %d)" % (
                     hc["cost_index"], lakh(hc["median_claimed"]), lakh(hc["peer_median_claimed"]), hc["n"], hc["peer_n"]),
                 "Median stay": "%.0f days vs peers %.0f" % (hc["median_los"], hc["peer_median_los"]),
                 "Deduction on settled claims": "%s%%" % h["deduction %"],
                 "Top diagnosis blocks": ", ".join("%s (%d)" % kv for kv in h["top_blocks"].items())}),
        table_html(ci.head(8).merge(t["hospitals"][["hospital_key", "hospital_name"]], on="hospital_key")[
            ["hospital_name", "hospital_city", "icd_block", "n", "median_claimed", "peer_median_claimed", "cost_index",
             "median_los", "peer_median_los"]]))))
    # B6 #16: Data quality, How it grows, Roadmap and asks tabs removed for the demo (PDF keeps roadmap + asks).

    nav = "".join('<button data-t="%s" onclick="show(\'%s\')">%s</button>' % (i, i, esc(n)) for i, n, _ in S)
    secs = "".join('<section id="%s"><h2>%s</h2>%s%s</section>' % (i, esc(n), BANNER, body) for i, n, body in S)
    page = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>GNN_FWA demo (synthetic data)</title>
<style>%s</style></head><body><header><h1>Connecting policy, sourcing and claims data: a graph view of FWA</h1>
<p>Demo on synthetic data with our real column names | review signals, not accusations</p></header><nav>%s</nav>%s
<footer>Synthetic data. Generated by src/export/build_static_html.py.</footer><script>%s show('%s');</script></body></html>""" % (
        CSS, nav, secs, JS, S[0][0])
    ext = re.findall(r'<(?:script|link)[^>]+(?:src|href)=["\']https?://', page)
    if ext:
        raise RuntimeError("external script/style links found: %d" % len(ext))
    path = path_for(settings, "outputs", "demo_html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    return path, len(page)


def main():
    import time
    t0 = time.time()
    path, size = build()
    print("wrote %s (%.1f MB) in %.1f s" % (path, size / 1e6, time.time() - t0))


if __name__ == "__main__":
    main()
