"""Manager PDF report, built LAST from the tested B3 outputs (outputs/tables, outputs/insights.json).

    python -m src.export.build_pdf        (writes outputs/GNN_FWA_demo_report.pdf)

Kept deliberately simple (user request, 30 Nov 2026): portfolio, early claims, hospital cost comparison,
review signals, roadmap and asks (B6: data quality and how-it-grows dropped). The agent-hospital nexus / ring-style story is
NOT in the PDF (it stays in the HTML demo); its signal is excluded from the PDF counts.
Fonts: built-in Helvetica, so only plain ASCII symbols are used (Rs, ->, >=).
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from src.clean.pipeline import load_processed
from src.common import load_settings, load_yaml, path_for, project_root
from src.export.build_static_html import md_table, numbered_list

BLUE, HIGHLIGHT, INK, MUTED, GRID = "#3B6EA5", "#C8553D", "#222222", "#666666", "#E3E6EA"
EXCLUDED_FLAG = "f_agent_hospital"          # nexus / ring-style signal: not in the PDF
ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=17, textColor=colors.HexColor("#1F3B57"), spaceAfter=6)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=13, textColor=colors.HexColor("#1F3B57"), spaceBefore=10, spaceAfter=4)
BODY = ParagraphStyle("b", parent=ss["BodyText"], fontSize=10, leading=14, spaceAfter=4)
SMALL = ParagraphStyle("s", parent=BODY, fontSize=8.5, leading=11, textColor=colors.HexColor(MUTED))
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=12, bulletIndent=2)
CELL = ParagraphStyle("c", parent=BODY, fontSize=8.5, leading=10.5, spaceAfter=0)


def P(text, style=BODY):
    return Paragraph(text, style)


def bullets(items):
    return [Paragraph(x, BUL, bulletText="-") for x in items]


def table(rows, widths, header=True, font=8.5):
    data = [[Paragraph(str(c), CELL) for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9CED6")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("FONTSIZE", (0, 0), (-1, -1), font), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF2F6")))
    t.setStyle(TableStyle(st))
    return t


def _axes(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#999999")
    ax.tick_params(colors=INK, labelsize=8, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def bar_chart(path, labels, values, title, ylabel, fmt="%.1f", highlight=None, hline=None, hline_label="",
              rotate=0, size=(7.2, 3.0)):
    fig, ax = plt.subplots(figsize=size, dpi=200)
    cols = [HIGHLIGHT if (highlight is not None and l == highlight) else BLUE for l in labels]
    bars = ax.bar(range(len(values)), values, color=cols, width=0.6)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt % v, ha="center", va="bottom", fontsize=7.5, color=INK)
    if hline is not None:
        ax.axhline(hline, color=MUTED, linestyle="--", linewidth=1)
        ax.text(len(values) - 0.5, hline, " " + hline_label, va="bottom", ha="right", fontsize=7.5, color=MUTED)
    ax.set_xticks(range(len(values)))
    ax.set_xticklabels(labels, rotation=rotate, ha="right" if rotate else "center", fontsize=6.5 if any("\n" in l for l in labels) else 7.5)
    ax.set_title(title, fontsize=9.5, loc="left", color=INK)
    ax.set_ylabel(ylabel, fontsize=8, color=MUTED)
    _axes(ax)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def hbar_chart(path, labels, values, title, size=(7.2, 2.4)):
    fig, ax = plt.subplots(figsize=size, dpi=200)
    y = range(len(values))[::-1]
    ax.barh(list(y), values, color=BLUE, height=0.55)
    for yy, v in zip(y, values):
        ax.text(v, yy, " %d" % v, va="center", fontsize=7.5, color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=7.5)
    ax.set_title(title, fontsize=9.5, loc="left", color=INK)
    for s in ("top", "right", "bottom"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0, labelsize=7.5)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def hbar_compare(path, labels, values, title, highlight, vline, vline_label, size=(7.2, 3.6)):
    """Horizontal bars (long hospital names stay readable), one highlighted bar, peers' median as a line."""
    fig, ax = plt.subplots(figsize=size, dpi=200)
    y = list(range(len(values)))[::-1]
    ax.barh(y, values, color=[HIGHLIGHT if l == highlight else BLUE for l in labels], height=0.6)
    for yy, v in zip(y, values):
        ax.text(v, yy, " %.2f" % v, va="center", fontsize=7.5, color=INK)
    ax.axvline(vline, color=MUTED, linestyle="--", linewidth=1)
    ax.text(vline, -0.75, " " + vline_label, fontsize=7.5, color=MUTED, va="top")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=7.5)
    ax.set_xlabel("Rs lakh", fontsize=8, color=MUTED)
    ax.set_title(title, fontsize=9.5, loc="left", color=INK)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(length=0, labelsize=7.5)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def img(path, width_cm=17):
    from reportlab.lib.utils import ImageReader
    w, h = ImageReader(str(path)).getSize()
    return Image(str(path), width=width_cm * cm, height=width_cm * cm * h / w)


def lakh(x):
    return "Rs %.2f lakh" % (float(x) / 1e5)


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor(MUTED))
    canvas.drawString(2 * cm, 1.2 * cm, "SYNTHETIC DATA - real column names, made-up values. Findings are review signals, not accusations.")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, "Page %d" % doc.page)
    canvas.restoreState()


def build(settings=None):
    settings = settings or load_settings()
    tdir = path_for(settings, "output_tables")
    T = {p.stem: pd.read_csv(p) for p in tdir.glob("*.csv")}
    F = json.load(open(path_for(settings, "outputs") / "insights.json", encoding="utf-8"))
    t = load_processed(settings)
    assets = path_for(settings, "outputs") / "report_assets"
    assets.mkdir(exist_ok=True)
    k = dict(zip(T["kpis"]["metric"], T["kpis"]["value"]))
    num = lambda key: int(float(k[key]))
    e = T["ecr_by_business_type"].set_index("Business type")
    e90 = "Early claim rate, 90 days %"
    icfg = load_yaml("config/insights.yaml")
    cf = T["claim_flags"]
    keep_flags = [f for f in ["f_early_claim", "f_non_disclosure", "f_high_cost_hospital", "f_los_outlier", "f_long_chain"]]
    labels = T["flag_summary"].set_index("flag")["signal"]
    any5 = int(cf[keep_flags].any(axis=1).sum())
    hc, h = F["hospital_cell"], F["hospital"]
    story = []

    # ---------------- page 1: summary
    story += [P("Connecting policy, sourcing and claims data", H1),
              P("<b>A graph view for Fraud, Waste and Abuse (FWA) review - demo on synthetic data</b>", BODY),
              P("Prepared 30 Nov 2026. All numbers come from synthetic data that uses our real column names; "
                "they show what the method produces, not facts about our portfolio.", SMALL), Spacer(1, 8),
              P("What we did", H2)]
    story += bullets([
        "Joined the three tables we already have - <b>policy-member</b>, <b>sourcing</b> (channel to agent) and "
        "<b>claims</b> - into one connected view: %s records and %s links." % (f"{F['graph']['nodes']:,}", f"{F['graph']['edges']:,}"),
        "Built simple, explainable measures on top: early-claim ratios, a hospital cost comparison against same-city peers, "
        "and five rule-based review signals for each claim. No machine-learning model is needed for these.",
        "Everything is generated from one config file and re-runs end to end in under a minute, in a Databricks notebook too."])
    story += [P("Portfolio at a glance", H2),
              table([["Policies", "Members", "Premium", "Number of claims", "Claims per 1,000 members", "Loss ratio", "Rejected (of decided)"],
                     [f"{num('Policies'):,}", f"{num('Members covered'):,}", "Rs %s cr" % k["Premium (Rs crore)"],
                      f"{num('Number of claims'):,}", k["Claims per 1,000 members"], "%s%%" % k["Loss ratio %"],
                      "%s%%" % k["Rejected (repudiated + denied) % of decided"]]],
                    [2.2 * cm, 2.2 * cm, 2.4 * cm, 2.0 * cm, 3.0 * cm, 2.0 * cm, 3.2 * cm]),
              P("Loss ratio = incurred claims / written premium. Number of claims counts each hospital stay once; %s further "
                "claims are extensions on the same stays." % f"{num('Extension claims'):,}", SMALL),
              P("Key takeaways", H2)]
    story += bullets([
        "<b>Read the early claim rate per business type.</b> %.1f%% of new-business claims start within 90 days of policy "
        "start, against %.1f%% for renewals: new policies have an initial waiting period, so what counts as 'normal' differs "
        "by type and a new-business policy that claims early stands out." % (e.loc["New business", e90], e.loc["Renewal", e90]),
        "<b>Same treatment, very different price.</b> %s in %s charges a median of %s for %s (%s), "
        "%.1fx the other hospitals in the city, with a similar length of stay." % (
            h["name"].title(), h["city"], lakh(hc["median_claimed"]), hc["icd_block"],
            t["claims"].set_index("icd_block")["icd_block_desc"].drop_duplicates().get(hc["icd_block"], "").lower(), hc["cost_index"]),
        "<b>A short review queue.</b> %s of %s claims (%.1f%%) trip at least one of five simple signals, e.g. a diabetes or "
        "hypertension admission within 90 days of a policy where the member declared no such condition (%d claims)." % (
            f"{any5:,}", f"{len(cf):,}", 100 * any5 / len(cf), int(cf["f_non_disclosure"].sum()))])
    story.append(PageBreak())

    # ---------------- page 2: early claims + channels
    story += [P("1. Early claims and sourcing channels", H1),
              P("An early claim is an admission soon after the policy starts. On a <b>new business</b> policy this can point to an "
                "undisclosed condition or a mis-sold policy; on a <b>renewal</b> it is normal, because the customer was already "
                "covered. So the ratio is always shown per business type.", BODY)]
    bt = T["ecr_by_business_type"]
    story.append(img(bar_chart(assets / "ecr.png", list(bt["Business type"]), list(bt[e90]),
                               "Early claim rate: share of claims admitted within 90 days of policy start", "% of claims",
                               fmt="%.1f%%", size=(7.2, 2.6)), 15))
    cs = T["channel_summary"]
    ecol = [c for c in cs.columns if c.startswith("New business early claim rate")][0]
    story += [P("By sub-channel", H2),
              table([["Sub-channel", "Policies", "Premium (Rs cr)", "Number of claims", "Loss ratio %",
                      "New business early claim rate (90 days) %"]] +
                    [[r["Sub-channel"], f"{int(r['Policies']):,}", "%.1f" % r["Premium (Rs cr)"], f"{int(r['Number of claims']):,}",
                      "%.1f" % r["Loss ratio %"], "%.1f" % r[ecol]] for r in cs.to_dict("records")],
                    [3.2 * cm, 2.2 * cm, 2.8 * cm, 2.0 * cm, 2.0 * cm, 5.0 * cm]),
              P("The same table can be produced for every level below (zone, region, area, branch, sales manager, agent), "
                "each compared with its peers under the same manager.", SMALL),
              PageBreak()]

    # ---------------- page 3: hospital cost
    p = t["claims"][~t["claims"]["is_child"]]
    cell = p[(p["hospital_city"] == hc["hospital_city"]) & (p["icd_block"] == hc["icd_block"])]
    bars = cell.groupby("hospital_key").agg(n=("claim_id", "size"), med=("claimed_amount", "median")).reset_index()
    bars = bars[bars["n"] >= 3].merge(t["hospitals"][["hospital_key", "hospital_name"]], on="hospital_key")
    bars = bars.sort_values("med", ascending=False)
    block_desc = t["claims"].set_index("icd_block")["icd_block_desc"].drop_duplicates().get(hc["icd_block"], "")
    story += [P("2. Hospital cost comparison", H1),
              P("For each diagnosis group we compare a hospital's <b>median claimed amount</b> with the other hospitals in the "
                "same city (the <b>cost index</b>). We only score a hospital where it has at least 10 claims for that diagnosis "
                "group, so one expensive case cannot make a hospital look bad. Below: %s (%s) in %s." % (
                    hc["icd_block"], block_desc.lower(), hc["hospital_city"]), BODY),
              img(hbar_compare(assets / "hospital.png", [n.title() for n in bars["hospital_name"]], list(bars["med"] / 1e5),
                               "Median claimed amount, %s, %s (hospitals with 3+ claims)" % (hc["icd_block"], hc["hospital_city"]),
                               h["name"].title(), hc["peer_median_claimed"] / 1e5, "city peers' median"), 15.5)]
    story += bullets([
        "<b>%s</b>: median %s against %s at other %s hospitals - a cost index of <b>%.2fx</b> (%d claims vs %d peer claims)." % (
            h["name"].title(), lakh(hc["median_claimed"]), lakh(hc["peer_median_claimed"]), h["city"], hc["cost_index"],
            hc["n"], hc["peer_n"]),
        "Median stay is %.0f days against %.0f for peers, so most of the gap is price per case, not longer stays." % (
            hc["median_los"], hc["peer_median_los"]),
        "Next step in practice: share with the provider/network team to check tariffs and package rates for this hospital."])
    top = T["hospital_cost_index"].head(5).merge(t["hospitals"][["hospital_key", "hospital_name"]], on="hospital_key")
    story += [P("Highest cost indices across the book", H2),
              table([["Hospital", "City", "Diagnosis group", "Claims", "Median claimed", "City peers", "Cost index"]] +
                    [[r["hospital_name"].title(), r["hospital_city"], r["icd_block"], int(r["n"]), lakh(r["median_claimed"]),
                      lakh(r["peer_median_claimed"]), "%.2fx" % r["cost_index"]] for r in top.to_dict("records")],
                    [4.0 * cm, 2.4 * cm, 2.4 * cm, 1.5 * cm, 2.6 * cm, 2.4 * cm, 1.7 * cm]),
              PageBreak()]

    # ---------------- page 4: review signals + example claim
    fs = [(labels[f], int(cf[f].sum())) for f in keep_flags]
    story += [P("3. Claim review signals", H1),
              P("Each incoming claim is checked against five simple rules that use only what is known when the claim arrives. "
                "The number of rules a claim trips is its <b>signal score</b>; higher scores are reviewed first. A signal is a "
                "reason to look, not a finding of fraud.", BODY),
              img(hbar_chart(assets / "signals.png", [l for l, _ in fs], [n for _, n in fs],
                             "Claims tripping each signal (out of %s)" % f"{len(cf):,}"), 16),
              table([["Signal", "Exact rule (thresholds are adjustable)"]] +
                    [[labels[f], icfg["flag_rules"][f]] for f in keep_flags], [6.5 * cm, 10.5 * cm])]
    c = F["claims"][0]
    sig = [s for s in c["signals"] if s != labels[EXCLUDED_FLAG]]
    decl = ", ".join("%s %s" % (k2.replace("_indicator", "").replace("ped_flag", "PED"), "yes" if v else "no")
                     for k2, v in c["member_declared"].items())
    story += [KeepTogether([P("Example: what the reviewer sees for one claim", H2),
              table([["Claim / policy", "%s / %s (%s policy, issued %s)" % (c["claim_id"], c["policy_number"], c["business_type"], c["issue_date"])],
                     ["Admission", "%s, day %d after the policy started; stay %d days" % (c["doa"], c["days_since_issue"], c["los_days"])],
                     ["Diagnosis", c["icd"]],
                     ["Claimed", "%s - %d%% of the city median for this diagnosis group" % (lakh(c["claimed_amount"]), c["cost_vs_city %"])],
                     ["Declared at issue", decl],
                     ["Signals", "; ".join(sig)]], [3.5 * cm, 13.5 * cm], header=False)])]
    ch = F["chain"]["episode"]
    story += [KeepTogether([P("Example: an extension chain with rising amounts", H2),
              img(bar_chart(assets / "chain.png", ["Claim 1"] + ["Ext. %d" % i for i in range(1, len(ch))],
                            [x["claimed"] / 1e5 for x in ch], "Claimed amount per claim, hospital stay %s" % ch[0]["claim_id"],
                            "Rs lakh", fmt="%.2f", size=(7.2, 2.3)), 15),
              P("Each follow-on claim is larger than the last (%s in total). Most hospital stays have zero to two extensions." % lakh(
                  sum(x["claimed"] for x in ch)), SMALL)]),
              PageBreak()]

    # ---------------- page 5: roadmap and asks
    root = project_root()
    road = md_table(root / "archive/docs/01_scope_and_demo.md", "## 6.")
    road = road[~road["Phase"].str.startswith("P0")]
    road["Deliverable"] = road["Deliverable"].str.replace(r"\s*->\s*ring detection", "", regex=True) \
        .str.replace(r"\s*→\s*ring detection", "", regex=True)
    asks = numbered_list(root / "archive/docs/01_scope_and_demo.md", "## 7.")
    asks = [a.replace(" for P4", " for a later phase").replace("the open questions below", "our open data questions (list ready)")
            for a in asks]

    story += [P("4. Roadmap and asks", H1),
              table([list(road.columns)] + road.values.tolist(), [5.0 * cm, 2.5 * cm, 9.5 * cm])]
    story += [Spacer(1, 6)] + [Paragraph(a, BUL, bulletText="%d." % (i + 1)) for i, a in enumerate(asks)]

    path = path_for(settings, "outputs", "report_pdf")
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=1.8 * cm, title="GNN_FWA demo report (synthetic data)", author="Risheek")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return path


def main():
    print("wrote", build())


if __name__ == "__main__":
    main()
