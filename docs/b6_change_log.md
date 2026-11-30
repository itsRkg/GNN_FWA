# B6 change log: wording / terminology changes (HTML + PDF)

Started 1 Dec 2026 (Session 7). The user reviews the HTML page by page, with the matching PDF sections.
Changes are **noted here first** and applied together at the end of the session, then everything is rebuilt and checked.

| # | Where (HTML tab / PDF page) | Current text | New text | Status |
|---|---|---|---|---|
| 1 | HTML tab 1 tile; PDF p1 "Portfolio at a glance"; all places using "claim episodes" | "Claim episodes" / "Claims (episodes)" (6,006) | **"Number of claims"** = 6,006, with sub-note "+1,500 extension claims on the same hospital stays" (an episode = one hospital stay; extensions belong to it) | Agreed; **Applied 1 Dec** |
| 2 | Data: `policy_member_table` (HTML tab 1 preview) + generator, cleaning, YAML, checks | `n_ped_members` (policy-level count repeated on every member row) | **`ped_flag`**: member-level 0/1. Synthetic rule: 1 when the member declared a chronic condition (assumption, replaces A14). Real column name to confirm | Agreed (code change); **Applied 1 Dec** |
| 3 | Everywhere: HTML tiles, treemap "Colour: ICR" button + hover, sub-channel table, agent card; PDF tables, footnote, takeaways | "Incurred claims ratio" / "ICR" | **"Loss ratio"** (firm term). PDF footnote: "Loss ratio = incurred claims / written premium". "Claimed loss ratio" unchanged | Agreed; **Applied 1 Dec** |
| 4 | Everywhere: "ECR-30/90/180 %" headers, treemap colour + hover, sub-channel table, agent card; PDF p1 takeaway, p2 chart + table | "ECR" / "early-claim ratio" | **"Early claim rate"** (e.g. "Early claim rate, 30 / 90 / 180 days %"). Definition unchanged: share of claims admitted within N days of policy start. No early-claim loss ratio is added (user: not a firm metric) | Agreed; **Applied 1 Dec** |
| 5 | HTML tab 3 treemap hover (+ `hierarchy_rollup.csv` column) | "siblings' median" includes the node itself; shown even with 1 qualifying sibling | Siblings' median **excluding self**; show "not enough peers" when fewer than 2 siblings have >= 5 fresh claims | Agreed (code change); after #10 it applies to `hierarchy_rollup.csv` / any replacement table, not a treemap hover; **Applied 1 Dec** |
| 6 | Review signal "Early claim on a new policy" (`config/insights.yaml`), HTML tab 5, PDF p4 rule table + counts | 60 days | **90 days**, aligned with the early claim rate. Flag counts / review-queue numbers will change | Agreed (config change); **Applied 1 Dec** |
| 7 | Graph: YAML, builder, HTML tab 2 picture + counts | `Partner` node type (15) + `UNDER_PARTNER` edge (143) | **Removed from the graph.** Raw partner columns stay in the synthetic tables (user: synthetic data doesn't matter) | Agreed (code change); **Applied 1 Dec** |
| 8 | Graph: YAML, cleaning, builder, queries, projections, cards, HTML agent graph, checks; bible D2/D20 | Separate `Intermediary` node type (750) + `SUPERVISES` (SM -> agent) | **No Intermediary node.** The agent is a `SalesPerson` (role "Agent", key `agent_code`). Any SalesPerson can sell directly (an RM may source policies too), so **`SOURCED`: SalesPerson -> Policy** (any role). Intermediary's edges move to SalesPerson: agent -> SM becomes a `REPORTS_TO` step (self-loop on SalesPerson); `AGENT_HOSPITAL` becomes SalesPerson -> Hospital. Edge labels otherwise unchanged; self-loops (REPORTS_TO, EXTENSION_OF, PARENT) stay. Synthetic data keeps agents as the sellers (real data: how a direct sale by a manager shows up -> Q11) | Agreed (code change); **Applied 1 Dec** |
| 9 | HTML tab 2 schema picture | Free-floating layout | ~~Fixed left-to-right layout~~ -> **keep the floating layout as before**; only the Intermediary and Partner boxes disappear | Cancelled |
| 10 | HTML tab 3 "Sourcing hierarchy explorer" | Treemap (channel -> ... -> agent) + sub-channel table | **Remove the tab for the demo** (user: gives business no direct view; low-level people hidden; real hierarchy will clutter). No replacement for now ("Sales team watch-list" table parked for later). Sub-channel table moves to tab 1 under the early-claim table (PDF p2 keeps it). Tabs renumber 1-8 | Agreed; **Applied 1 Dec** |
| 11 | HTML tab 3 (agent story) card row | "Claims / ICR" | **"Claims / LR"** | Agreed; **Applied 1 Dec** |
| 12 | HTML agent card; sub-channel table header (tab 1 after #10, PDF p2); PDF wording | "Fresh early-claim ratio" | **"New business early claim rate"** = claims on new-business (fresh) policies admitted within 90 days of start. **Port is NOT included** (port is separate: "port/rollover") | Agreed; **Applied 1 Dec** |
| 13 | HTML tab 3 (agent story) lift table | Shrunk lift only defined in a sentence | **No separate box.** Add one clearly marked **illustration row** to the lift table: a small seller with 5 claims in the city, all 5 at one hospital with 5% city share -> raw lift 20x, expected 0.25, shrunk (5+1)/(0.25+1) = 4.8, which ranks below the top agent (16 claims, shrunk 5.7) even though its raw lift is higher. Header "lift_shrunk" -> "Lift (adjusted for small numbers)" | Agreed; **Applied 1 Dec** |
| 14 | Everywhere business type is shown (HTML tables, cards, PDF chart/table/text) | business_type values "fresh" / "port" / "renewal" | Display labels **"New business"**, **"Port/rollover"**, **"Renewal"** (label map in config; underlying data values unchanged, real values to map later) | Agreed; **Applied 1 Dec** |
| 15 | HTML Claim 360 signal table | Columns: signal, claims, share % | Add an **exact rule** column (same rules as the PDF p4 rule table, e.g. "New business or port/rollover policy, admitted within 90 days of start") | Agreed; **Applied 1 Dec** |
| 16 | HTML tabs after Hospital 360 | Tabs "Data quality the graph exposes", "How it grows", "Roadmap and asks" | **Removed from the HTML for the demo** (user). Final HTML tabs: 1 The problem, 2 One connected graph, 3 Agent story, 4 Claim 360, 5 Hospital 360. PDF scope: see #17 | Agreed; **Applied 1 Dec** |
| 17 | PDF p5 (+ p1 takeaways) | p5: Data quality + How it grows + Roadmap and asks; p1 has a data-quality takeaway | **p5 keeps Roadmap and asks only**; data-quality and how-it-grows sections removed; the p1 data-quality takeaway removed so the PDF stays consistent | Agreed; **Applied 1 Dec** |

## Pages reviewed
- [x] 1. The problem (PDF p1 "What we did / Portfolio at a glance / Key takeaways", p2 early-claim chart)
- [x] 2. One connected graph
- [x] 3. Sourcing hierarchy explorer (removed, #10)
- [x] 4. Agent story (HTML only; now tab 3)
- [x] 5. Claim 360 (PDF p4; now tab 4)
- [x] 6. Hospital 360 (PDF p3; now tab 5) - no changes
- [x] 7. Data quality (PDF p5) - removed from HTML (#16)
- [x] 8. How it grows (PDF p5) - removed from HTML (#16)
- [x] 9. Roadmap and asks (PDF p5) - removed from HTML (#16)

## Applied
All pages reviewed 1 Dec 2026. #1-#8 and #10-#17 applied (#9 cancelled). Full rebuild from a clean folder: B1 29/29, B2 16/16, B3 6/6; HTML (5 tabs) renders offline with 0 external requests / 0 JS errors; PDF 5 pages, no nexus/ring wording. Extra fix found while applying: the floating graph pictures now re-fit when their tab opens (they were drawn while hidden and opened off-screen).
