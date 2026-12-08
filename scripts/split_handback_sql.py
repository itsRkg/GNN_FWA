"""Split section 11 of a fwa_g hand-back into one SQL/Python file per cell + an index."""
import re, sys, os
src, out = sys.argv[1], sys.argv[2]
text = open(src, encoding="utf-8").read()
sec = text[text.index("## 11. All SQL"):]
phases = [("Phase A", None), ("Phase B", "phase_B_fwa_checks_datapull_v2"), ("Phase C", "phase_C_fwa_datapull_v2"),
          ("Phase D", "phase_D_checks")]
# locate phase headings
marks = [(m.start(), m.group(1)) for m in re.finditer(r"^### (Phase [A-D])", sec, re.M)]
extra_at = sec.find("Cells run separately before Phase D")
def phase_of(pos):
    if extra_at != -1 and pos > extra_at:
        return "phase_D0_adhoc_before_D"
    cur = None
    for p, name in marks:
        if p <= pos:
            cur = name
    return dict(phases)[cur]
blocks = [(m.start(), m.group(1), m.group(2)) for m in re.finditer(r"```(sql|python)\n(.*?)```", sec, re.S)]
fails = [(m.start(), m.group(1).strip()) for m in re.finditer(r"^> \*\*FAILED\*\* — (.*)$", sec, re.M)]
rows, seq = [], {}
for pos, lang, body in blocks:
    ph = phase_of(pos)
    ids = re.findall(r"(?:CHECK_ID:\s*|^--\s*|^#\s*)(FWA-G-[A-Z0-9]+[a-z]?(?:-CHK)?)[ \t]*(?:\||$)", body, re.M)
    cid = ids[0] if ids else ("FWA-G-C03-grain-check" if "Separate grain check" in body else "header")
    # a FAILED note sits right before the failed cell (§10: C02 v1, C02-CHK v1)
    prev_fail = [f for f in fails if f[0] < pos and not any(b[0] > f[0] and b[0] < pos for b in blocks)]
    status = "FAILED (superseded)" if prev_fail else ""
    if not status and cid == "FWA-G-C07":
        status = "superseded by C21"
    if not status and cid == "FWA-G-B04" and "vw_noc_ssrs" in body:
        status = "superseded by the second B04"
    seq[ph] = seq.get(ph, 0) + 1
    tables = re.findall(r"(?:CREATE OR REPLACE TABLE|INSERT INTO)\s+abhi_bi_platform_prod\.ga\.(\w+)", body)
    tables += re.findall(r'saveAsTable\(f"\{CAT\}\.(\w+)"\)', body)
    name = f"{seq[ph]:02d}_{cid.replace('FWA-G-', '')}"
    if tables:
        name += "_" + tables[0].replace("fwa_g_", "")
    if status.startswith("FAILED"):
        name += "_FAILED"
    elif status:
        name += "_SUPERSEDED"
    ext = ".py" if lang == "python" else ".sql"
    os.makedirs(os.path.join(out, ph), exist_ok=True)
    head = (f"-- Source: fwa_g hand-back 8 Dec 2026, section 11 ({ph}), copied as run.\n" if ext == ".sql"
            else f"# Source: fwa_g hand-back 8 Dec 2026, section 11 ({ph}), copied as run.\n")
    if status.startswith("superseded"):
        head += f"-- STATUS: ran fine, but {status} (hand-back). Kept for the record.\n"
    if status.startswith("FAILED"):
        note = prev_fail[-1][1]
        head += (f"-- STATUS: FAILED on Databricks: {note}\n-- Superseded; kept for the record only. Do not re-run.\n")
    open(os.path.join(out, ph, name + ext), "w", encoding="utf-8").write(head + "\n" + body.rstrip() + "\n")
    rows.append((ph, name + ext, cid, ", ".join(dict.fromkeys(tables)) or "—", status))
# superseded-but-succeeded cells
SUPER = {"C07": "replaced by C21 (fwa_g_node_branch with branch_name)",
         "B04_first": "first B04 (vw_noc_ssrs city) replaced by second B04 (dim_customer_address)"}
idx = ["# fwa_g build SQL — index", "",
       "Copied exactly from section 11 of `docs/handbacks/fwa_g_handback_20261208.md` (office AI run, 8 Dec 2026).",
       "One file per notebook cell, in run order within each phase folder. Re-run order = folder order, then file number.", "",
       "Notes:",
       "- Phase B and Phase C notebooks reuse the ids C01–C04 for different cells; the folder tells them apart.",
       "- `*_SUPERSEDED` files ran but were replaced by a later cell.",
       "- `*_FAILED` files failed on Databricks and were replaced by later cells (hand-back §10). Do not re-run.",
       "- Phase B has two `B04` cells: the first (vw_noc_ssrs city) was replaced by the second (`dim_customer_address`).",
       "- Phase C `C07` (branch node) was replaced by `C21` (adds branch_name).",
       "- `D02b` inserts 147 member nodes; D01 and D02 were not re-run after it.",
       "- `phase_D0_adhoc_before_D` = two checks run in chat before Phase D (results in their comments).", "",
       "| Folder | File | Cell id | Table written | Status |", "|---|---|---|---|---|"]
idx += [f"| {a} | `{b}` | {c} | {d} | {e} |" for a, b, c, d, e in rows]
# table -> file map
tmap = {}
for a, b, c, d, e in rows:
    if d != "—" and not e.startswith("FAILED"):
        for t in d.split(", "):
            tmap.setdefault(t, []).append(f"{a}/{b}")
idx += ["", "## Which file builds each table", "", "| Table | Built by (in run order; the last one is the current table) |", "|---|---|"]
idx += [f"| {t} | " + " → ".join(f"`{p}`" for p in v) + " |" for t, v in sorted(tmap.items())]
open(os.path.join(out, "README.md"), "w", encoding="utf-8").write("\n".join(idx) + "\n")
print(len(rows), "cells;", len(tmap), "tables")
