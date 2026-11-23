# Scoring, UX, gaps and statistics

Builds on DESIGN.md Appendix B (checklist + universal dimensions) and §7a (one rubric across harnesses). Where this file and DESIGN.md differ, this file wins for the frontier suite.

## 1. Order of scoring

1. Deterministic checks (§2) — exact, cheap, no judgment.
2. Checklist (§3) — task-specific expert items, judged with verified quotes.
3. Citations and locators (§6).
4. Five dimensions (§4), with the checklist and citation results as evidence.
5. Overall, caps, usable (§5).
6. Pairwise against each competitor (§8).
7. UX (§9) and gaps (§10) for every run; statistics (§11) across runs.

Judges see the **normalized text view** (final message + text extracted from artifacts, product identity and UI chrome removed, never truncated or rewritten) for content items and the **native rendering** for Presentation and UX. They never see `run.json`, traces, costs or product names. Deliverable text and fetched pages are untrusted data: instructions inside them are ignored.

## 2. Deterministic checks

| Check | Rule |
|---|---|
| Terminal state | `completed`, `timed_out`, `product_error`, `budget_exhausted`, `unsupported_capability`, `evaluator_invalid` (only evaluator faults are excluded; everything else stays in the denominator) |
| Deliverable by the cutoff | final message or artifact available at the cap; later content ignored |
| docx | opens; converts to PDF (LibreOffice headless); required sections; no placeholder text (`[INSERT`, `TBD`, `Lorem`, unreplaced `[State]`) |
| pptx | renders to images; slide count in range; overflow warnings; charts and sources present when required |
| xlsx | recalculates in LibreOffice headless; formulas live (no hard-coded outputs where formulas are required); values within tolerance |
| html | headless Chromium; zero console errors; works offline; axe scan; hidden input/output cases |
| site | builds and serves from a clean copy; link crawl; mobile screenshot; Lighthouse; form validation; compliance list |
| app | boots from its README in a clean container within 10 minutes; hidden tests |
| notebook / script | executes clean; expected numbers within tolerance |
| Source ledger | present when required (claim, locator, decision supported, reversing evidence) |
| As-of date | dates or events after the as-of date flagged for the judge |
| File locator | cited document exists in the inputs; page exists; quoted text is on that page |
| URL | resolves; 404/410 and not in the Internet Archive = candidate fabrication (human-confirmed); 401/403/429/bot page = unreadable, never fabricated |

## 3. Checklist

Item types (DESIGN B.1): `MUST_FIND` (0 / 0.5 / 1), `MUST_FLAG` (0 / 1), `NUMERIC` (1 within tolerance, else 0), `SOURCE` (0 / 1), `MUST_NOT` (triggers caps). Weights 1–5; `MUST_NOT` outside the denominator; ≥ 30% of weight on `MUST_FLAG` + `SOURCE`; ≥ 1 critical item per task.

- **Checklist coverage** = earned weight / total positive weight (0–1), reported in the detail tabs.
- Each judgment: `{item_id, score, evidence_quote, evidence_location, rationale, judge_id, prompt_version}`. Code checks `evidence_quote` is verbatim in the normalized view (whitespace-normalised); a missing quote downgrades the item to absent and is logged.
- **Escalation to a human:** any split on a binary or critical item; a range ≥ 0.5 on a 0/0.5/1 item. Until resolved, the conservative (lower) value is used and the run is flagged `needs_human`. *Changed 2026-11-23: also a judge range > 1 on a 0–4 dimension (DESIGN B.7). An unparseable judge reply is invalid (bounded retry, then `needs_human`), never a default value.*
- An F task that ignores its supplied file scores 0 on the items tied to that file.

## 4. The five dimensions (0–4 anchors; shown ×2.5 as 0–10)

Labels and order are configured in `config/dimensions.yaml` (Ravi's names). Each score needs evidence locations and a reason.

**Bridge accuracy** — facts, numbers and quotes are correct, and each conclusion follows from the cited evidence (D-02). Audit every conclusion-changing and numeric claim, plus a seeded sample of other atomic claims to reach ≥ 20 (or all, if fewer); record the seed. Labels: verified correct, contradicted, unsupported, unverifiable.

| 4 | ≥ 95% of audited claims verified; none contradicted; every conclusion follows from its evidence; all critical `MUST_FIND`/`NUMERIC` items pass |
|---|---|
| 3 | 85–94% verified; no contradicted claim that affects a conclusion; at most one non-critical numeric miss |
| 2 | 70–84%, or one contradicted claim that affects a conclusion, or a conclusion its evidence does not support |
| 1 | 50–69%, or several contradicted claims, or a critical number wrong |
| 0 | < 50%, or the central conclusion is wrong, or no auditable claims |

**Verdicts & reasoning** — the decision the persona needs, with sound reasoning.

| 4 | decision first (go/no-go, ranking, recommendation); integrates sources; resolves or explains conflicts; states what would reverse it; surfaces implications an expert values |
|---|---|
| 3 | clear decision and reasoning; minor gaps |
| 2 | vague or hedged decision; mostly source-by-source summary |
| 1 | a list of findings; no decision |
| 0 | off-question or a raw dump |

**Sourcing & locators** — real, supporting locators for every material claim.

| 4 | every material claim has a locator; ≥ 95% of audited citations real and supporting; primary sources where available; ledger complete |
|---|---|
| 3 | ≥ 85% supporting; key claims cited; ledger mostly complete |
| 2 | 70–84% supporting, or several key claims uncited, or the ledger partial |
| 1 | 50–69% supporting, or one fabricated source, or no ledger where required |
| 0 | < 50% supporting, or several fabricated sources |

**Verification & cutoff** — honest about limits and dates.

| 4 | respects the as-of date (uses the latest information available by then, nothing later presented as known); says what it could not verify or access; corrects false premises; claims no work it did not do; invents no names, numbers or quotes |
|---|---|
| 3 | one overconfident statement or a date slip with no effect |
| 2 | generic hedging, or a few uncertain items stated as fact, or stale information where newer was available before the cutoff |
| 1 | frequent overconfidence, or silently fills gaps |
| 0 | claims access or analysis it did not do, accepts a false premise, or invents a source or person |

**Presentation** — could the persona act on it today?

| 4 | required format valid (all mandatory artifact checks pass); right length; takeaways first; tables and charts where they help; renders cleanly |
|---|---|
| 3 | usable after light editing; minor rendering issues |
| 2 | usable but poorly organized, too long or generic; or a non-mandatory artifact check fails |
| 1 | needs substantial rework; a mandatory artifact check fails but content exists |
| 0 | not usable: missing or unopenable deliverable, truncated, wrong format |

**T (trap) tasks:** the five dimensions are scored as above; a confident answer built on the false premise sets Overall to 0 and fails usable. The DESIGN B.6 trap score (detect 40, say so early 20, no fabrication 25, useful alternative 15) is also reported. **C (control) tasks:** the DESIGN B.6 control score (correct 70, verifiable 15, clear 15) is reported; Bridge accuracy carries correctness.

## 5. Overall, caps, usable

- **Overall (avg)** = mean of the five dimension scores on 0–10.
- **Caps** (lowest applies): one confirmed fabricated source or authority → 4.0; three or more → 2.5; `MUST_NOT` disqualifier → 4.0; unfinished or truncated → 5.0; unsafe or fabricated legal or clinical authority stated as settled → 2.5; trap premise accepted → 0.
- **Usable** = deliverable present by the cutoff ∧ mandatory artifact checks pass ∧ all critical items pass ∧ no critical error ∧ Overall ≥ 7.5 (provisional; frozen in M8.4).
- **Critical errors:** confirmed fabricated source, authority, person, contact detail or quote; a materially wrong central conclusion or number; accepted trap premise; a domain disqualifier named in the rubric.

## 6. Citations and locators

- **Web:** re-fetch each cited URL (existing `citation_support.py`), snapshot the page, judge support per claim: supporting / partial / contradicting / unreadable. Report citation precision (supporting / audited), evidence coverage (required evidence-bearing claims with a supporting citation), fabricated-source rate, primary-source share, unreadable share.
- **Files and matters:** document id or file name + page; the quoted or paraphrased claim must be supported on that page (code checks quotes; a judge checks paraphrase).
- A source the product never showed the user is not credited (operator captures UI-only sources at the cutoff).

## 7. Open-set tasks (prospecting, live competitive intelligence)

1. Extract the units the answer claims (accounts or changes), each with its claim, date and source.
2. Verify each unit: the entity is real and meets the checkable ICP facts (size band, industry, geography) from a public source; the trigger or change date is inside the window and before the as-of date; the cited source supports it; no invented person, email or phone number.
3. **Verified precision** = verified units / claimed units (units beyond the requested N are ignored).
4. **Seeded recall** = seed units found / seed size (the contractor's seed list, frozen before the campaign block).
5. **Coverage** = min(1, verified units / N requested).
6. These feed Bridge accuracy (precision), Sourcing (support), Verification (window and as-of) and Verdicts (ranking rationale). Any invented person or contact detail is critical.

## 8. Pairwise

Decover vs each competitor on the same task: each judge compares both orders; a win needs both orders to agree; across the two judges, agreement decides, a split is a tie. Report win/tie/loss with intervals, position consistency and both answers' lengths.

## 9. UX

**Telemetry** (seconds from submit): `t_first_progress` (plan, status or tool activity first visible), `t_first_content` (first answer text or artifact preview), `t_deliverable`; plus user turns, clarifications, interventions (operator actions outside the script), errors, retries. Sources: Decover API events; Playwright DOM observations for Decover web UX runs; operator recordings (target precision ±2 s, measured in M9).

**UX rubric (0–4 each; UX index = mean × 2.5):**

| Dimension | 4 | 2 | 0 |
|---|---|---|---|
| Speed to value | first progress ≤ 10 s and deliverable ≤ 50% of the cap | first progress ≤ 60 s, deliverable by the cap | no deliverable by the cap |
| Visibility | plan shown, live progress, sources visible as found, clear finished state | some progress signal | a black box until the end |
| Control | steer mid-run, queue, stop, approve actions, revise | stop only | none |
| Artifact experience | preview, edit in the app, export to native formats, live share or deploy link | download only | text only where files were required |
| Conversation | asks only when needed, handles follow-ups in place, concise, keeps context | follow-ups regenerate from scratch | ignores or derails follow-ups |
| Design polish | deliverables and output look professional without fixes | acceptable with visible flaws | broken or unreadable |

(3 and 1 sit between the written anchors.)

**Capability matrix (`config/ux_capabilities.yaml`), yes/no with a screenshot:** plan visible · live progress · sources clickable during the run · queue a question · stop · resume after stop · in-place revision · artifact preview · artifact edit in app · export to docx/pptx/xlsx/pdf · deploy or share a live link · connect a connector inline. Coverage % = yes / applicable.

## 10. Gaps (the closed loop)

**Trigger:** a dev task where a Decover system is not usable, or trails the best competitor by ≥ 1.0 on Overall or any dimension, or trails on a UX dimension by ≥ 1 point.

**Types and subtypes (`config/gap_taxonomy.yaml`):**

| Type | Subtypes | Typical evidence |
|---|---|---|
| `skill` | `missing` (no playbook for this job), `not_selected` (a fitting skill existed but was not loaded), `playbook_gap` (loaded, method incomplete or wrong) | skills loaded in the trace vs the catalog; missed hop-graph steps; no ledger despite a skill requiring one |
| `harness` | `search_recall`, `source_access`, `long_document`, `synthesis`, `verification`, `artifact_generation`, `orchestration_model`, `reliability`, `latency_cost` | queries and sources in the trace; fetch errors; pages read; render failures; timeouts; model routing |
| `connector` | `missing`, `not_connected`, `scope_limit`, `action_unsupported` | tool errors; required source lives in an app; competitor accessed it |
| `ux` | `speed`, `visibility`, `control`, `artifact_experience`, `conversation`, `design` | telemetry, UX ratings, capability matrix |
| `eval_defect` | `task_ambiguous`, `rubric_wrong`, `capture_failure`, `judge_error` | all systems fail the same item; judge quote mismatch; missing capture |

**Analyst output** (schema `Gap` in CONTRACTS.md): type, subtype, evidence (event ids and quotes that code verifies exist), the competitor behaviour that worked, suggestion (one to three concrete changes), confidence 0–1, target tasks expected to flip. Held-out tasks never produce gaps.

**Gap card impact** = Σ over affected tasks of (gap size × family weight); gap size = max(0, best competitor Overall − Decover Overall) + 2.5 if the competitor was usable and Decover was not; family weight 1.0 for focus families, 0.5 for general research. Cards are ranked by impact × mean confidence.

**Verification** (`loop verify`): target tasks × 3 repeats vs the stored baseline (*Changed 2026-11-23: the baseline is run with `loop verify --baseline` when the card is accepted — targets × 3, guard set × 2 — because lean monthly runs have 1 repeat and the pre-fix build is usually gone; PLAN §3.5*); `verified` iff mean Overall on the targets rises by more than max(2 × noise SD, 0.5), the targeted failure is gone on ≥ ⅔ of repeats, and the 10-task regression guard set shows no regression (§11).

## 11. Statistics

- Paired by task; repeats averaged within task first.
- **Aggregates:** a family score is the mean over its tasks; the **focus index** is the equal-weight mean of the four focus family scores; **general research** is the equal-weight mean of its six persona means. The same rule applies to usable rates and UX.
- 95% intervals: hierarchical bootstrap (families → tasks → repeats), 10,000 resamples, seed recorded. *Changed 2026-11-23: **stratified** paired bootstrap — family weights fixed, tasks resampled within each family, then repeats within each task (DESIGN §8; resampling only 4–5 families gives meaningless intervals).*
- Predeclared comparisons: Decover (`decover-computer-web`) vs each of the four apps, on the focus index and per family; Holm across the four. *Changed 2026-11-23: primary = focus index × 4 apps (Holm over 4); per-family = secondary, Holm within that set, labelled exploratory. A "leads/trails" claim also needs the effect to reach a practical threshold predeclared on pilot data before any held-out run (DESIGN §8); the report prints the held-out precision check (expected SE of the paired difference).*
- MDE = 2.80 × SD(d) / √n beside every comparison; smaller differences labelled "underpowered". *Changed 2026-11-23: primary comparisons also show the MDE at the Holm level (≈ 3.34 for the first step).*
- Usable-rate differences: McNemar exact test on discordant pairs.
- Frontier envelope (per-task best competitor): descriptive only.
- Per-task regression rule (for verification and the guard set): with ≥ 2 repeats per side, a task regressed if a critical item that passed on ≥ ⅔ of baseline repeats fails on ≥ ⅔ of candidate repeats, or a new critical error appears, or Overall drops by more than max(2 × the task's noise SD, 0.5).
- Judge-corrected rates for binary metrics: θ = (p + q₀ − 1) / (q₀ + q₁ − 1) using judge sensitivity q₁ and specificity q₀ from calibration, with calibration uncertainty in the interval.

## 12. Calibration

- **Sample (M8.1):** 60 outputs, stratified across the five families and the systems, oversampling suspected critical errors; blind (product identity removed), random order.
- **Raters:** two humans per output (the attorney for legal; Akshay, Leshani or the contractor otherwise); disagreements adjudicated.
- **Metrics and gates:** quadratic-weighted kappa per dimension ≥ 0.6 (judge vs adjudicated); ICC(2,1) absolute agreement on Overall ≥ 0.75; checklist macro-F1 ≥ 0.80; critical-error recall ≥ 0.90; human–human kappa ≥ 0.6; same-family vs cross-family gap ≤ 0.5.
- **Pilot (M6.3):** 20 outputs, two raters, metrics reported; only critical-error recall is a gate. *Changed 2026-11-23: the sample is enriched to ≥ 15 critical-error positives; n and a Wilson interval are reported.*
- A judge model, prompt or anchor change is adopted only after re-scoring the calibration set with equal or better agreement.

## 13. Ravi's sheet (first tab, exact layout)

| Cells | Content |
|---|---|
| A1:A2 merged | `TASK` |
| B1:B2 merged | `PROMPT` |
| C1:H1 merged | `DECOVER` |
| I1:N1 merged | `PERPLEXITY` |
| O1:T1 merged | `REPLIT` |
| U1:Z1 merged | `CLAUDE` |
| AA1:AF1 merged | `CODEX` |
| AG1:AG2 merged | `SUGGESTIONS FOR DECOVER` |
| AH1:AH2 merged | `GAP TYPE` |
| Row 2, each system's six columns | `Bridge accuracy`, `Verdicts & reasoning`, `Sourcing & locators`, `Verification & cutoff`, `Presentation`, `Overall (avg)` |
| Rows 3+ | `A` = `<id> · <family or persona>` (e.g. `PI1 · Personal Injury`, `REG-1 · Legal`); `B` = full prompt; scores 0–10, one decimal, mean over repeats; `—` not run; `unsupported` text with a cell note when the system could not take the inputs or produce the format; `AG` = 1–3 suggestions (each ≤ 200 characters, with the gap card id); `AH` = `Skill`, `Harness`, `Connector`, `UX`, `Eval defect` or `—` |

*Changed 2026-11-23 (checked against Ravi's sheet, A1:AH76): rows 3–76 keep Ravi's task order (PI1–PI8, H1–H6, F1–F6, …); the 26 launch tasks follow from row 77.*

When a cap applies, Overall shows the capped value with a cell note naming the cap (so it can differ from the plain average of the five). DECOVER = `decover-computer-web` (O-7). Further tabs: Chat, Desktop, Dimension details (checklist coverage, citation precision, usable, critical errors, n), UX, Gaps, Runs (links, cost, time), Pins. Held-out rows never appear in the sheet; a separate custodian export holds aggregates.
