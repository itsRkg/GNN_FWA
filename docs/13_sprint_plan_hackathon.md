# 13 · Sprint plan to the hackathon + minimum checks

Status: plan, 7 Dec 2026 (Session 12). Goal: **GNN trained on derived features by Thu 10 Dec**; strong content for the hackathon presentation (**assumed Tue 15 Dec**, confirm). Rule for this sprint: **simple and fast over complete.** The checks below are the minimum that stops us presenting a wrong result; they are not the best possible checks.

---

## 1. Data scope (confirmed 7 Dec)

| What | Scope | Role |
|---|---|---|
| Claims | all scoped cashless claims intimated from 2022-01-01 (~432k) | graph structure (nodes) |
| Labelled claims | 64,374 | **training / evaluation rows only** (loss computed only on these) |
| Policy terms, members | only those linked to a scoped claim (any issue year) | nodes |
| All policies issued from 2022 (~4.2M terms) | counts per seller × month (`fwa_g_seller_exposure`) + source of the hierarchy | **not nodes** |
| Hospitals, sellers, managers, branches | all linked | nodes |
| Label known date | `dod + 10 days` (fallback intimation + 10), **assumption A25** | time cut for label-based features |

Agent / manager features use **all** claims and policies (volumes, rates) and, for "earlier fraud" features, only labelled claims known before the scored claim. Training rows are always the 64k labelled claims.

Training cost: XGBoost loads the 64k rows (small). The GNN loads the node / edge arrays once (a few hundred MB) and each step only touches a sampled neighbourhood of a batch of claims, so step time does not grow with graph size.

---

## 2. Day plan

| Day | Office AI | Us (notebooks) | Output |
|---|---|---|---|
| **Tue 8 Dec, AM** | `docs/12` MUST items: node / edge / label / exposure tables, hierarchy map, MUST checks | v1 folder ready to run | `fwa_g_*` tables |
| **Tue 8, PM** | SHOULD items; hierarchy tables after OK; hand-back file when asked | **v1 XGBoost** (L0) + checks C1–C5 below | v1 numbers vs 65 % / 56.7 % |
| **Wed 9** | — | **v2 graph features** (hospital / agent / member / policy / pair history, same-stay, simple hierarchy roll-up, earlier-fraud features under A25) + **graph-signal check C6** + v2 XGBoost + ablation v1 vs v2 | ablation table, lift chart |
| **Thu 10** | — | **v3 GNN**: HeteroData from `fwa_g_*`, claim nodes carry the v2 feature row, 2-layer hetero GraphSAGE, temporal neighbour sampling, collapse check C8 | v3 vs v2 numbers |
| **Fri 11** | — | Reasons: SHAP → templates; case-file subgraph (HTML) for 3–5 graph-caught claims; Louvain clusters on agent–hospital | reason samples, case files, cluster view |
| **Sat 12 – Mon 14** | — | Slides (6-slide flow, `docs/11` §8); sensitivity check C9 if time; buffer | deck |
| **Tue 15** | — | Present | — |

---

## 3. Minimum checks (our side; one notebook cell each)

| # | Check | When | Decision |
|---|---|---|---|
| C1 | Positive share by label source × year (from T10) | before v1 | if one source is ~all positive or one year is very different, report results per source; consider dropping that source from training |
| C2 | Leak screen: single-feature AUC on later months + missingness gap by label (`docs/10` K3) | before v1 | AUC > 0.75 alone or missing-gap > 5 pp → drop or explain before use |
| C3 | Amounts: non-positive share by label per amount column (C-2) | before v1 | ≤ 0 → null; a column whose zeros follow the label → outcome → drop |
| C4 | Health: share of claims with a health version before term start | before v1 | low share → leave health out for the hackathon |
| C5 | Split: per train / val / test n and positives (≥ 1,000 each), same-stay groups kept together | before v1 | fix the months |
| C6 | **Does fraud cluster?** Lift of "earlier positive (A25) at the same hospital / agent / member / agent × hospital" vs none (`docs/09` §9 G1, simplified) | Wed | **This is the key slide.** Lift ≥ 1.5 → graph story; lift ≈ 1 → lead with interpretation and clusters, not accuracy |
| C7 | Hubs: top sellers / hospitals by count; dummy seller codes (T5, P-7) | Wed, before features | drop dummy codes from graph features |
| C8 | Within-hospital AUC (v2 and v3); embedding cosine similarity (v3) | Wed / Thu | if within-hospital AUC ≈ 0.5 the model only learned "which hospital"; say so |
| C9 *(if time)* | Earlier-fraud features with lag +10 / +90 / +180 days | Sat | if the gain collapses with a longer lag, report it |

**Not doing before the hackathon:** balance SI full check, ICD version check, hospital ↔ ROHINI detail, hierarchy cycles, community stability, Isolation Forest, node2vec, M4 blend, GNN explainers (SHAP on v2 + case files are the reasons).

---

## 4. What we present (from `docs/11` §8)

1. Blind spot of a single claim row.
2. The graph (node and edge types, all claims as context).
3. C6 lift chart: fraud clusters around hospitals / agents / pairs.
4. Ablation: v1 → v2 → v3 at the current model's alert volume.
5. One graph-caught case file (reason text + subgraph).
6. Clusters / hierarchy roll-up view + roadmap.

Every slide that uses earlier-fraud features carries the note: *"label assumed known 10 days after discharge (A25)"*.
