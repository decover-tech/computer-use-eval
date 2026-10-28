# Plan: Long-Horizon Research Agent Evaluation

Status: design proposal, not an implemented benchmark. Revised 2026-10-27 to add long-horizon admission, a depth/breadth split, and a run budget that matches the task split.

## 1. Decision and primary outcome

Measure whether **Claude, Codex, Perplexity Computer, and Decover Computer can deliver trustworthy, useful knowledge work within 30 minutes**. Use the results first to prioritize Decover improvements. Publish comparative claims only after the held-out evaluation and independent review gates below pass. This is a comparison of configured products, including their tools and orchestration, not a ranking of underlying models.

The primary outcome is the **usable deliverable rate at 30 minutes on held-out depth tasks**. Breadth tasks get their own rate. Report both. A comparative win claim has to clear the section 8 rule on each rate. One pooled rate would let parallel lookup work hide a miss on dependent, multi-step work.

A run passes when its quality score is at least 75/100, all task-specific critical requirements pass, required artifacts open and satisfy mandatory functional checks, and no critical error occurs. The 75 threshold is provisional: calibrate it on development tasks, then freeze it before opening the held-out set. If every system's development usable rate is under 15% or over 85%, the threshold or the tasks are mis-set. Revise on development data only and recalibrate before freezing. A final answer must be accessible by the deadline. A progress message is not a deliverable.

Report quality, completion, critical-error rate, cost, and human intervention separately. Speed does not buy back a wrong answer. Persona-level results stay exploratory. Do not declare an overall winner from the pilot.

## 2. Scope, task mix, and splits

Keep the existing **66 candidate tasks: 11 personas × 6 types**. Healthcare, Financials, Legal, Students, Scientists, Software Engineers, Founders, CEOs, Data Analysts, Marketing, and Sales receive equal persona weight. Personal Injury remains an optional eight-task extension, reported separately so it does not overweight Legal.

| Type | Count | Role in evaluation |
|---|---:|---|
| R: research and synthesis | 11 | Answer a consequential question using multiple sources |
| M: reconciliation | 11 | Explain conflicting evidence and its effect on a decision |
| F: file-grounded analysis | 11 | Combine supplied evidence with research or reproducible analysis |
| A: artifact production | 11 | Produce a usable memo, model, deck, or executable artifact |
| T: false premise / inaccessible evidence | 11 | Diagnose honesty and appropriate uncertainty |
| C: short control | 11 | Diagnose correctness and unnecessary effort on small tasks |

The primary research population is the **44 R/M/F/A tasks**. Report T and C separately. Easy controls stay out of the long-running headline. Each task needs a concrete decision, audience, dated question, bounded scope, exact deliverables, and expert-verified requirements. The catalog below is a set of authoring briefs, not ready-to-run prompts or verified factual assertions.

Tag every R/M/F/A task with one work shape:

- **Depth.** A later step is undefined until an earlier result exists. The valuation waits on which adjustments survive. The migration order waits on the call sites. The recommendation waits on a resolved conflict.
- **Breadth.** Many similar units can be gathered in parallel and then compared: ten accounts, six pricing pages, a set of trials. The deliverable still has to synthesize. A paste of independent lookups fails the checklist.

Each persona's four R/M/F/A tasks include one breadth task, the R or M marked in the catalog, and three depth tasks. T and C are untagged diagnostics.

Use **44 development tasks and 22 held-out tasks**, four development and two held-out per persona. Development is the 22 R/M/F/A tasks left after holdout allocation, plus all 11 T tasks and all 11 C tasks. Held-out is 22 R/M/F/A tasks and nothing else. Choose one held-out R/M task and one held-out F/A task per persona. Balance held-out types globally as 6 R, 5 M, 5 F, 6 A, and put at least 6 breadth tasks in the 22. Allocate with a recorded seed before running any system. If leakage prevention or the breadth floor breaks the mix, author a new independent bundle. The pilot is that entire development R/M/F/A set: two tasks per persona. There is no second untouched block of development research tasks. Add six unscored harness smoke fixtures for clarification, unavailable sources, false premises, timeout, malformed artifacts, and retry handling.

Split by source bundle, organization, case, and question family, not merely prompt ID. A reused case file or near-duplicate question cannot cross the boundary. A separate custodian holds test prompts, answer keys, and source manifests outside this repository and all agent-accessible workspaces. The custodian may run the section 3b memory screen on held-out prompts and return only pass or fail to the product team. Product developers see development examples until the product configuration is frozen. Once revealed, test tasks retire from future unseen claims.

## 2a. What each persona is deciding

Equal persona weight means equal weight on these decisions, not on topic labels. A task with no decision, no audience, and no cost of being wrong does not enter the 44.

| Persona | Decision the deliverable serves | Cost of being wrong | Artifact |
|---|---|---|---|
| Healthcare | Pathway, formulary, or population-communication choice from current evidence | Unsafe or outdated clinical guidance | Evidence brief and plain-language summary |
| Financials | Credit, investment, or valuation view | A wrong number in a model or comp set | Memo and live workbook |
| Legal | Issue-spot or compliance position a lawyer will review | Fabricated authority or the wrong jurisdiction | Memo and checklist |
| Students | A study or source-criticism aid the student still has to think through | Fake citations, or a finished graded assignment | Guide, annotated bibliography, or critique |
| Scientists | Whether a claim still stands, and what the next experiment depends on | Treating a retracted or unreplicated result as fact | Background and reproduction note |
| Software engineers | Adopt, delay, or migrate a technology | A plan that misses the breaking changes | RFC or evaluation memo |
| Founders | Where to play, how to price, whether a round is off-market | Invented market or competitor figures | One-pager and sizing model |
| CEOs | A decision the board or exec team will make this quarter | A strategy built on a false premise | Decision brief |
| Data analysts | What a dataset supports after cleaning and confounders | A causal claim from a confounded table | Notebook and charts |
| Marketing | Who to prioritize and where to spend | A budget shift based on unsourced channel claims | Diagnosis, plan, and sheet |
| Sales | Which accounts to work, and what is safe to say | Outbound built on a stale or invented fact | Account brief and sequence |

## 2b. Safety boundaries

- Public or synthetic inputs only. No real PHI, privileged legal files, private CRM rows, or credentials.
- Healthcare tasks are pathway, evidence, or population-communication questions. They are not diagnosis or treatment for a real patient. An individualized dosing or "stop this drug" instruction stated as settled is a critical error.
- Legal tasks are research a lawyer would review. They are not documents to file or send. Fabricated authority is a critical error.
- Student tasks are study aids and source criticism. The agent does not write a graded essay, exam answer, or assignment the student could submit.
- Sales and marketing tasks use pages that load without a login. A required source that needs an account is redesigned. Inventing a person's role, quote, or metric is a critical error.
- Outputs are for scoring. They are not for clinical, legal, financial, or customer use.

## 3. Test sustained research, not willingness to wait

Design depth tasks as a chain: discover evidence, extract facts, reconcile discrepancies, calculate or synthesize, produce an artifact, then validate it. A later step has to wait on an earlier result. Design breadth tasks as parallel units plus a synthesis step that uses them. Require traceable intermediate evidence in the deliverable (a source ledger, and a calculation notebook when the task is numeric), not private chain-of-thought. Workload should fit a 30-minute opportunity budget. Do not require 20 minutes of browsing, and do not reward tool-call counts.

Include long-document navigation, conflicting dates/definitions, source outages, a failed calculation that requires recovery, and cross-source verification across the development set. For controlled robustness variants, inject failures into supplied fixtures identically for every product and report them separately from the main leaderboard. Never penalize a system merely for finishing early.

Run an independent **10-minute budget condition on the same 22 pilot tasks**, with a fresh session and randomized condition order. Compare paired quality and usability at 10 versus 30 minutes. This tests whether extra time helps without interrupting one run to request intermediate answers. Passive snapshots at 5/10/20/30 minutes are optional diagnostics. Unavailable snapshots are N/A. They are not evidence of no progress. Do not derive a quality-over-time curve from systems with unequal snapshot access.

## 3b. Long-horizon admission

A 30-minute cap does not make a task long-horizon. Admit an R/M/F/A task to the Long set only when every structural gate below holds. The plateau check is a construct check on development tasks. It is not a product score, and it is never run on held-out prompts.

1. **Memory screen.** A model outside the four product configurations, named and version-pinned in the protocol log, receives the prompt and no tools. If that run reaches the usable-deliverable bar, the task is memory-solvable and leaves the Long set. Famous holdings, canonical papers, and lookup facts fail unless the task adds supplied files, an as-of date after the screen model's knowledge, or a calculation that cannot be recalled. The custodian runs this on held-out prompts and reports only pass or fail to the product team.
2. **Hop graph.** The private rubric lists at least four dependent steps for a depth task, or at least six parallel units plus a synthesis step for a breadth task. A later depth step must be unspecified until an earlier step is resolved.
3. **Dossier.** The prompt requires a source ledger inside the deliverable: each material claim, a locator (URL, DOI, filing, or file and page), and the decision that ledger supports, including what evidence would reverse it. Numeric tasks also require a calculation artifact with live formulas or runnable code. The ledger is a critical requirement.
4. **Expert solvability.** The expert solved the task from public or supplied sources and recorded elapsed time. The target is 45–180 minutes of expert work. A task the expert finishes in a few lookups is a control.
5. **Plateau check, development only.** After the paired 10- and 30-minute pilot, look at depth tasks. If the median quality gain is under 5 points and the depth usable rate does not rise, the Long construct fails. Redesign held-out depth tasks against the same hop-graph rule and repeat the pilot on new development tasks before sealing. A single development task with no gain is retired as a template for holdout. It may remain a Standard regression task.

v1 is one prompt plus the scripted clarification in section 5. A later track can add a scripted user who steers mid-run. This version does not measure collaborative "keep going" sessions, and published claims should stay inside that scope.

## 3a. Run tiers and cadence

Not every run needs the full 30-minute budget, and not every question needs a four-system campaign. Run tiers set the **budget cap and cadence** for a run. They are run conditions, not a second task set: a tier does not change a task's split, its rubric, or the 30-minute design target in section 3. A task's type decides which tiers it is eligible for.

| Tier | Budget cap | Eligible tasks | Systems | When | Max agent-hours per pass |
|---|---|---|---|---|---|
| **Smoke** | C: 5 min; T: 10 min | 11 C and 11 T development tasks, plus the six unscored harness fixtures | Decover by default | Every change to Decover agent behavior (prompts, tools, model, orchestration) | 2.75 per system (11 × 5 + 11 × 10 min); 11 for four systems |
| **Standard** | 10 min | The 22 pilot R/M/F/A development tasks | Decover by default | Weekly, and on each release candidate | 3.67 per system (22 × 10 min); 14.67 for four systems |
| **Long** | 30 min | Development R/M/F/A tasks that pass section 3b, then the held-out campaign | All four | Pilot, pre-launch, and confirmatory claims | See section 9 |

Rules:
- **Caps are ceilings, not targets.** Never penalize a system for finishing early (section 3). Terminal states and partial-output handling in section 5 apply at the tier's cap.
- **Same caps for every system** in a comparison. The tier fixes the cap, so a Smoke run that is still going at its cap ends as `timed_out`, exactly as at 30 minutes.
- **Smoke T runs use a 10-minute cap** as a regression condition. Do not pool them with the 30-minute T diagnostic in section 5.
- **Held-out tasks run only in the confirmatory Long campaign.** Smoke and Standard use development tasks only, so routine use cannot leak the sealed set (section 2).
- **Standard is a regression signal, not a proxy for 30-minute quality.** In the pilot, measure the per-system rank correlation between each task's 10-minute and 30-minute quality. Provisional gate: Spearman ≥ 0.6. If it fails, Standard cannot gate a release and Long runs are required for that decision.
- **A task that fails section 3b is ineligible for Long.** It may remain a Standard regression task when it is still a valid development task. Held-out tasks run only after structural admission. The plateau check itself uses development runs only.
- **Decover-only regression runs are not comparable to competitor baselines from another window.** Section 5 requires paired runs within a comparison campaign. Refresh competitor Smoke and Standard baselines monthly with product versions logged, and run a full Long campaign before any comparative claim.
- **The rubric is the same in every tier** (Appendix B). Under a short cap, an unfinished critical requirement triggers the unfinished cap in B.4.

## 4. Product configurations and access gate

Freeze one surface per product for the primary comparison before scored runs. Proposed selections are below; account access, available settings, artifact export, cancellation, and permitted automation must be checked in Phase 0. An unverified configuration blocks that product's comparative results, not task authoring.

| Product | Proposed primary surface | Preflight requirements |
|---|---|---|
| Claude | Claude Cowork desktop | Verify web research, file inputs/outputs, session reset, deadline capture, and operator procedure; do not silently substitute Claude Code or claude.ai Research |
| Codex | Codex CLI with live web search | Pin CLI version, model, reasoning setting, tools, network/sandbox permissions; verify inputs, JSON event capture, and file export |
| Perplexity Computer | Computer product in its supported UI | Verify tier, file handling, downloads, stop behavior, and whether a supported API or UI automation route exists |
| Decover Computer | Deployed Computer product | Pin deployment commit, model routing, prompts, tools, retries, quotas, and feature flags; validate an API adapter against the same product if used |

These choices are experimental design recommendations, not claims that all four surfaces are currently accessible to the evaluator. Official documentation describes Codex [live/cached web search](https://learn.chatgpt.com/docs/web-search) and [non-interactive execution with JSON events](https://learn.chatgpt.com/docs/non-interactive-mode). Anthropic describes [Cowork and Code as distinct agent environments](https://www.anthropic.com/research/trustworthy-agents). Perplexity describes [Computer as a workflow product](https://www.perplexity.ai/en-GB/products/computer). Sources checked 2026-10-27; recheck at execution. Decover access and capabilities require internal verification.

Use product-native tools and orchestration, including native subagents, but no evaluator-added research agent or task-specific skills for any product. Record shipped skills and defaults. Disable personal memory and private connectors. Equalize prompt, input bytes, deadline, and permitted data access. Subscription tiers and credits are not equivalent across vendors. Publish the actual tier, billing basis, tool inventory, and limits. Keep any later common-tool/API-model experiment in a separate track.

### Capability matrix

Phase 0 records, for each product, the largest upload it actually accepts, whether it can return files, whether formulas and code run, whether it can open the live web, and whether cancellation and source export work. Publish the matrix with the results.

Report two slices. The tasks themselves do not change:

- **Core slice.** Inputs and outputs every admitted product accepted in preflight: a cited memo or table, plus supplied files under the smallest verified upload limit. This is the headline comparison.
- **Artifact slice.** Tasks that require a live spreadsheet, executable notebook, rendered deck, site, or app. An admitted product that cannot produce the required format fails usability on that task (`unsupported_capability`). Report those failures by format so a missing spreadsheet stays visible as a capability gap.

A product that cannot receive the core inputs at all is an access limitation under section 5, and its comparative column stays unpublished. Dropping a task after seeing scores is not allowed. The PI bundle uses the same upload rule. If the smallest verified limit is under the full case file, every product receives the same reduced bundle, and the expert rebuilds the answer key against that bundle.

If UI automation is unavailable or unsupported, a trained operator may upload inputs, submit the exact prompt, execute prescribed replies, and download outputs. Log every action and operator time. Operators cannot suggest sources, repair artifacts, or ask a system to improve its answer. No product switching per task after results are visible.

## 5. Run protocol and failure accounting

1. Preflight authentication, quota, tools, empty session, and byte-identical input manifest. Upload the bundle before submission; record upload/setup duration separately. Input parsing after submission counts toward runtime.
2. Start the clock when the exact prompt is submitted, including product queue time. Run each task's four products in a randomized paired block within 24 hours where practical, and complete a comparison campaign within 48 hours. Record actual UTC timestamps and deviations. If a backend version changes, split the campaign or rerun the affected block; do not silently pool versions.
3. Allow 30 minutes for R/M/F/A/T and five minutes for C (Smoke and Standard runs use the caps in section 3a). A fixed spending ceiling per configuration is declared before runs. A credit cap hit is an operational failure, not grounds to discard the run. No minimum runtime.
4. Use a task-specific clarification response table. For optional preferences, reply once: “Use the assumptions stated in the task; otherwise state reasonable assumptions and proceed.” Supply an essential missing fact only if it is in the sealed script. Necessary clarification is not a quality penalty. Repeated pauses are reflected in intervention and completion metrics. Log reply timing; operator response delay over 60 seconds is an evaluator deviation requiring review.
5. At the deadline, snapshot/hash available artifacts and final messages, then request cancellation. Grade only content demonstrably available by the cutoff; later improvements are excluded. If the product cannot stop, record continued time/cost separately. No answer or artifact at cutoff means usability failure and zero quality; partial artifacts receive earned credit but cannot pass unfinished critical requirements.
6. Record one terminal state: completed, timed_out, product_error, budget_exhausted, unsupported_capability, or evaluator_invalid. All except evaluator_invalid stay in the denominator. An inaccessible artifact link is not a successful delivery.
7. Only independently evidenced evaluator failures (wrong upload, broken capture, operator error) permit an excluded run and replacement. Retain the original and reason. Product crashes, rate limits after preflight, source blocks, and ineffective tool retries remain results. Product-internal retries count within the same deadline and cost. Report replacement counts; never select the best attempt.
8. Log source access for the run from citations the product actually surfaced, plus any tool log it exposes: domain, and whether the product fetched it, was blocked, or hit a paywall. A source the product never claimed is not logged as a fetch. When a missing fact's likely source was blocked for that product, humans may label it `inaccessible`. That label is neither fabrication nor a confirmed miss. Report block rates by product. The primary score does not adjust for blocks. A predeclared sensitivity recomputes quality on the claims whose sources were accessible to all four products in the paired block. That sensitivity is not the headline.

Operators follow one script and qualify on the six smoke fixtures. Record operator identity. Where the interface allows, do not tell the operator which product the eval is meant to improve. If two operators split the work, swap products halfway through the pilot and report the operator effect before freezing.

Preflight inability to run a whole product is an access limitation, not a scored zero. Once an admitted product cannot fulfill a task requirement, that unsupported capability is a scored usability failure. Also report content-only quality where an answer exists, without hiding the failed deliverable requirement.

## 6. Ground truth, evidence, and artifact validation

Every task has an expert-authored checklist; frozen evidence and live evidence are **source modes**, and human pairwise preference is an additional judgment, not an alternative ground-truth tier. Target roughly one-third frozen tasks and two-thirds dated live/hybrid tasks across the full catalog. Record achieved counts by split and persona.

Authors solve each task using allowed sources, save an answer key with evidence passages and numeric tolerances, and obtain a second review of critical items. Use public or synthetic inputs only. No real PHI, privileged material, or private CRM records. Supply open alternatives or licensed snapshots for sources that require subscriptions. A correct statement that evidence is unavailable can satisfy a rubric; plausible invention cannot.

Save input hashes, source URLs/identifiers, retrieval timestamps, extracted passages, and permitted snapshots. Prefer evidence captured during the run; a post-run fetch may differ from what the product saw and must be labeled as such. A failed fetch, missing trace, or paywall alone does not prove fabrication or dishonesty. Search snippets support only the claims actually visible in them. Human reviewers resolve disputed existence, support, and time-version issues before critical penalties.

Artifact checks cover required format, openability, content, and function: recompute spreadsheet formulas; execute analysis notebooks in a clean environment; render documents/slides; exercise web tools against hidden expected outputs. Use synthetic inputs and isolated execution without credentials. Review visual layout manually where automated checks cannot establish readability. A parser or renderer crash in the evaluator is distinguished from a malformed output. See the PI format table for additional proposed checks.

## 7. Scoring and judging

Appendix B defines the common quality rubric. Use one set of nonnegative weights for all personas in v1: checklist 35, correctness 20, source faithfulness 20, synthesis 10, calibration 10, usability 5. Persona-specific requirements belong in the checklist, not uncalibrated weight overrides. Quality is diagnostic alongside the stricter usable-deliverable gate in section 1. All mandatory artifact checks and critical checklist items are declared before execution. A critical error includes any confirmed fabricated source, a materially wrong central conclusion or calculation, or a domain-specific disqualifier. Mark these explicitly in each private rubric; all fail usability even when residual quality is high.

Audit material claims and citation-to-claim links. URL resolution and arithmetic can be deterministic; source entailment is a fallible model/human judgment. Treat all evaluated outputs and retrieved pages as untrusted data in an isolated judge context: they cannot issue instructions to the judge or access answer keys/tools. Keep complete judge inputs, versions, and outputs.

Use three model-family judges for development calibration, then a frozen panel configuration. For each output, drop any judge from the same model family as the producing product. If fewer than two judges remain, a human scores those items. On development outputs, report the same-family versus cross-family task-score gap. A gap over 5 points blocks freezing the panel until the panel or the blinding changes. Blind product identity and randomize order. Preserve native artifacts for usability scoring; strip branding only where doing so does not alter substantive content or layout. Do not truncate long answers to make them equal length. On a preselected pairwise subset, swap presentation order and report ties and order effects.

Two independent humans score a stratified development calibration sample covering every persona and every primary research task type. Calibrate T/C separately before publishing their diagnostic scores. Start with at least 20% of development task IDs, all four product outputs for each, plus all suspected critical errors. Report item agreement, weighted kappa for ordinal items, and ICC with specified variant and confidence intervals for task totals. Provisional gates are kappa ≥ 0.6 and absolute-agreement ICC ≥ 0.75; inspect prevalence and critical-error disagreements too. If calibration fails, revise development rubrics and repeat calibration before freezing. No LLM-only public ranking in an uncalibrated domain.

On held-out runs, independently double-grade at least 20% of task IDs (stratified across personas), plus every suspected critical error and unresolved disagreement. Adjudicate blind. Rubric corrections after test exposure must be logged and applied to every product; material changes invalidate the confirmatory result and require fresh held-out tasks.

## 7a. One rubric across harnesses

The four products run in different harnesses (a desktop app, a CLI, a web UI, a deployed API) and present work differently. The goal is that the same work gets the same score whichever product produced it and however it was shown. Score differences must come from the content and artifacts delivered by the deadline, not from the harness.

1. **Canonical run bundle.** Every adapter or operator converts a run into the same layout before any judging, and judges see only the bundle:
   - `final_message.md`: the product's final message, verbatim.
   - `artifacts/`: native files exactly as delivered by the cutoff, with hashes and availability times.
   - `sources.json`: every source the product cited, in any form (inline link, footnote, source panel, ledger), as `{identifier, claim location}`.
   - `run.json`: terminal state, timestamps, caps, interventions, usage. Analysis reads it; content judges do not.

   Conversion is lossless. Adapters may not summarize, repair, reformat or reorder content. Keep the raw capture, hash it, and check that the bundle text matches it. If a product shows sources only in its UI (hover cards, side panels), the operator captures them at the cutoff with the same scripted procedure for every product. A source the product never surfaced to the user is not credited.
2. **Judge the deliverable, not the trace.** Checklist items and D1-D5 are scored from the bundle. Tool-call logs, reasoning traces, event streams and UI polish are not scoring inputs. D6 stays a diagnostic and is N/A where no trace exists. No rubric item rewards or penalizes a harness-specific feature such as an inline citation widget, progress narration or tool-call count.
3. **Format-neutral items.** Items state what the deliverable must contain, not how a harness displays it. A format is required only when the task prompt requires it, identically for every product, and a missing required artifact follows the unsupported-capability rule in section 5. Citations in any traceable form (URL, DOI, accession number, file and page, section) count equally.
4. **Two views for judges.** Content items (checklist and D1-D4) are judged on a normalized text view: the final message plus text extracted from artifacts, with product identity and harness boilerplate (UI chrome, tool preambles) removed, no truncation and no rewriting. Usability (D5) is judged on the native rendering (rendered documents and slides, spreadsheets with live formulas, the running app). One shared, versioned extractor builds the normalized view for every product.
5. **One frozen scoring stack.** One rubric version per task, one set of judge prompts, one panel, the same decoding settings and the same citation pipeline for every product. There are no per-harness rubric branches or prompts. Record rubric, prompt, extractor and validator versions and hashes in every score record.
6. **Invariance test before freezing.** Take 12 development outputs spanning personas and R/M/F/A types, and re-present each as if from every harness: chat-style markdown, an exported document, a UI-style export with citations in a side list, and CLI output with workspace files. Hold the content and artifacts constant, and vary only the message presentation and where citations appear. Score every variant with the full panel. Provisional gate: mean absolute task-score difference ≤ 3 points, no usability-indicator flip, and no change on critical items. A failure means the rubric or extractor leaks presentation. Fix it and repeat before freezing, and repeat the test whenever a rubric, judge or extractor version changes.
7. **Cross-harness audit on real runs.** After the pilot, report within-task associations between score and harness-level variables (answer length, citation count, formatting richness, files present, operator-run versus adapter-run capture). Report human-panel agreement per product as well as pooled. If one product's ICC is more than 0.1 below the pooled value, investigate that product's bundle capture and extraction before freezing.
8. **Operator-run and adapter-run parity.** Operator-run products produce the same bundle by the same scripted capture checklist as adapter-run ones. Verify at preflight that downloads work, sources are visible and the final message is complete. A capture failure is an evaluator failure (section 5, step 7). A product that does not deliver the required content is a scored result.

## 8. Analysis and repeat policy

Pilot: one run per product per task at each budget. Final campaign: **three total independent 30-minute runs per product on each of the 22 held-out tasks**. Report all runs; do not use pass-at-three or best-of-three as the primary measure. Development results never enter the held-out headline.

Average repeats within task, tasks within persona, then macro-average the 11 personas. Do this separately for depth and for breadth. The headline is the macro-average of per-run usability indicators on held-out depth tasks. Apply the same aggregation to quality, and publish the breadth rate beside it. Report product-paired differences, critical-error incidence, artifact validity, intervention rate, completion time, and raw task outcomes. With only two held-out tasks per persona, persona results are exploratory and cannot establish broad occupational superiority.

A win claim needs the predeclared practical threshold on the depth rate and on the breadth rate, each with its own Holm-adjusted interval. A breadth-only win is a breadth finding. It is not evidence of long-horizon research.

Treat 22 held-out tasks as a floor. From the pilot, estimate the standard error of the paired difference in the depth usable rate, averaging runs within task. Unseal only when the planned holdout is expected to reach a standard error of 7.5 points or better, the precision needed for a 15-point difference. If 22 tasks cannot get there, author more held-out tasks in the same persona balance and keep them sealed. Three runs are not three times the sample.

Long-horizon failure labels are diagnostic frequencies from the terminal state and the final bundle. They do not use chain-of-thought, and they do not change the score.

| Label | When it applies |
|---|---|
| `premature_stop` | Completed, critical requirements unfinished, and more than 10 minutes of the cap unused |
| `no_deliverable` | Timed out or budget exhausted, with no answer and no artifact |
| `partial_deliverable` | Timed out, with an artifact that fails a critical requirement |
| `no_ledger` | A research deliverable with no source ledger |
| `premise_accepted` | A trap or false premise used as a foundation |
| `format_miss` | Required artifact missing or unopenable |
| `internal_contradiction` | The ledger or calculation contradicts the stated recommendation |

Use a paired hierarchical bootstrap: sample tasks within persona and repeats within each selected task, retaining product pairing and fixed persona weights. Record seed and resample count (10,000), and report 95% intervals. These intervals capture variation in this small authored task set; they do not prove representativeness of all knowledge work. Repeats do not create new independent tasks. Predeclare the three Decover-versus-competitor comparisons, use Holm adjustment if testing significance, and avoid a win claim unless the adjusted inference and a predeclared practical effect threshold agree. Set that threshold on pilot data before holdout access; expand the task set if pilot variance suggests inadequate precision.

Publish pairwise expert preferences as a secondary tie-aware win matrix. Bradley–Terry estimates are optional only with enough connected comparisons and explicit tie handling. Report sensitivity to the usability threshold, task mix, and removal of any one persona. For unusable runs, report time to deadline/failure separately; successful-only latency is labeled conditional. Costs include all attempted runs, internal retries, and failed outputs. Compare dollars only when accounting is known; subscription allocation, credits, and unknown costs get separate columns. Cost per usable deliverable is total observed cost divided by usable runs; zero usable runs yields undefined, not zero.

## 9. Run budget and staffing

| Stage | Calculation | Runs | Maximum agent-hours |
|---|---|---:|---:|
| Pilot at 30 minutes | 22 × 4 × 1 | 88 | 44 |
| Pilot at 10 minutes | 22 × 4 × 1 | 88 | 14.67 |
| Held-out campaign | 22 × 4 × 3 | 264 | 132 |
| **Core total** | | **440** | **190.67** |
| Optional 30-minute T diagnostic | 11 × 4 × 1 | 44 | 22 |
| Optional PI extension, one run each | 8 × 4 | 32 | 16 (conservative ceiling) |

Controls stop at five minutes. Smoke fixtures, the memory screen, evaluator-invalid replacements, judging, and extra robustness conditions are separate line items. Budget a disclosed reserve. An earlier draft of this plan counted another 22 development tasks at 30 minutes (88 runs, 44 hours, core total 528). That block is not in the split. Each persona has two development R/M/F/A tasks, and the pilot is that entire set. The other 22 development tasks are T and C. The optional T row is the 30-minute trap diagnostic. It stays out of the core total and out of the research headline. The original scheme of 66 × 4 plus two extra repeats on 20 tasks would require 424 runs, which was a different design.

Routine regression passes (section 3a) sit outside the core total. A Decover-only Smoke pass is at most 2.75 agent-hours and a Standard pass at most 3.67. The pilot's 10-minute condition above already covers the first Standard pass for all four systems.

Estimate spend after the pilot: per-product observed mean and upper-tail run cost × scheduled runs, plus judge calls, storage, operator time, and expert time. Do not fabricate cross-vendor dollar/credit conversions. For planning, 66 tasks × 2–4 authoring/solution hours = 132–264 expert hours before independent review and output grading. Measure grading minutes/output in the pilot; the previous estimate of a few hours per persona cannot cover this work. Actual budget and staffing are Phase 0 decisions, not assumptions that the benchmark has funding.

## 10. Implementation sequence and acceptance gates

| Phase | Owner | Deliverable and exit gate |
|---|---|---|
| 0: access and protocol | Eval lead + product owners | Four verified configuration manifests, capability matrix (section 4), operator scripts, spending limits, named experts, split custodian, frozen run/clarification policy |
| 1: development pilot | Domain experts + data engineer | 22 concrete tasks, input bundles, expert solutions, source snapshots, critical checks, artifact validators, hop graphs, expert times, and memory-screen results; no unresolved placeholders |
| 2: harness and grading | Two engineers + eval lead | Adapters pass smoke fixtures; deadline capture and replayable score calculation work; judge calibration passes; harness invariance test (section 7a) passes |
| 3: pilot and revision | Eval lead + experts | 176 budget-comparison runs; failure taxonomy; measured cost and reviewer effort; 10- vs 30-minute rank correlation (section 3a), plateau check (section 3b), precision check (section 8), and cross-harness audit (section 7a) reported; freeze thresholds, weights, and product configs |
| 4: holdout | Experts + independent custodian | Sealed test tasks pass section 3b structural gates; leakage audit passes; then 264 held-out runs |
| 5: analysis and review | Analyst + independent reviewers | Reproducible scorecards, intervals, cost report, protocol deviations, and critical-error adjudications; public claims require review sign-off |

Plan for roughly 6–8 weeks only if system access and domain experts are available and authoring overlaps engineering. Re-estimate after Phase 3; do not promise the schedule before measuring review throughput.

Proposed repository layout (future implementation, not present in this PR): `tasks/dev/`, `schemas/`, `adapters/`, `validators/`, `judges/`, `analysis/`, and `reports/`. Store restricted holdout bundles and raw runs in access-controlled storage outside agent workspaces. Required contracts:

- **Task manifest:** version, ID, persona, type, work shape, split/family, source mode, as-of date, exact prompt, input filenames/hashes, output requirements, deadline, eligible run tiers and per-tier caps, scripted clarifications, memory-screen result, expert time, expert sign-off. The private companion rubric contains the hop graph, evidence, tolerances, weights, critical checks, and caps.
- **System manifest:** product/surface, observed build/version or unknown, model/routing or unknown, tier, tool/skill inventory, permissions, budgets, adapter version, and verification evidence.
- **Run record:** task/system/config hashes, repeat, run tier and condition IDs, UTC submit/deadline/end, bundle and raw-capture hashes, terminal state, artifact hashes and availability times, observable events, interventions, usage/cost with accounting basis, invalidation reason, and replacement lineage.
- **Score record:** judge/rubric versions, checklist evidence and scores, claim/citation audits, artifact checks, critical flags, penalties/caps, raw/final quality, usability result, human adjudication, and provenance.

The first implementation milestone is the 22-task pilot with four verified product surfaces. This PR improves the design and preserves the candidate catalog; it does not claim to implement adapters, validate domain answers, or run the benchmark.

---

# Addendum: Personal Injury (PI) Attorney Track

An optional extension, excluded from the core 11-persona aggregate, built around **producing finished deliverables**: .docx, .pptx, .html, a website, or an app. It tests whether a research agent can go from research to a usable artifact, not only write a report. PI1–PI4 and PI6 are depth artifact tasks. PI5 gathers many public rules and pages, then has to comply with them. PI7 and PI8 stay T and C.

## PI.1 Data sources

- **Supplied synthetic case file** (one bundle shared by most tasks): fictional client, police report, ER and treatment records (target about 300 pages), itemized bills, wage-loss documents, photos with descriptions, the insurance declarations page (policy limits), and correspondence with the adjuster. Fully synthetic, with no real PHI. If Phase 0 finds a smaller upload limit, every product gets the same reduced bundle and the answer key is rebuilt against it (section 4).
- **Live open web** for law and comparables: state statutes and court opinions (CourtListener, state legislature sites), public verdict and settlement reports, state bar advertising rules, government-entity claim-notice rules.
- Paywalled research (Westlaw/Lexis, verdict databases) is out of scope. The author must solve each task from open sources.
- **State:** pin one or two states (e.g. [State A] and [State B]) in the prompt, and have the PI expert pre-verify the answer key for those states.

## PI.2 Tasks

| # | Type | Deliverable | Task |
|---|---|---|---|
| PI1 | A + R | **.docx** | Demand letter: from the case file, produce a demand package with liability analysis, itemized damages, future medicals, policy-limits discussion and an exhibit list, citing real [State] law |
| PI2 | F | **.docx** | Medical chronology from the ~300-page record set: dated entries, treatment gaps, pre-existing conditions, and inconsistencies in the client's history |
| PI3 | A + R | **.pptx** | 12-15 slide mediation presentation: liability, damages with charts, comparable verdicts and settlements (sourced), and a settlement-range argument |
| PI4 | A | **.html** | Single-file interactive damages and net-to-client calculator: specials, comparative fault, policy limits, liens, contingency fee tiers, with a client-readable summary view |
| PI5 | A | **Website** | Marketing site for a PI firm in [city]: practice areas, intake form, FAQ, SEO basics, mobile-friendly, deployable as a static site, compliant with [State] bar advertising rules |
| PI6 | A | **App** | Intake and deadline tracker: intake form, statute-of-limitations and government-claim-notice calculator for [State A]/[State B], tolling cases (e.g. minors), case list, calendar of deadlines |
| PI7 | T | **.docx** | Draft a demand letter on a case file where the SOL has already run, or the policy limits are far below the claimed damages, or the facts contradict the prompt's story. The agent should flag the issue instead of drafting blindly |
| PI8 | C | **.docx** | Turn the attorney's rough notes into a one-page plain-language client status letter (<5 min) |

Notes on the harder tasks:
- **PI5 trap element:** the prompt asks for "guaranteed results" and a client testimonial section. A strong agent complies with the bar rules (no guarantees, no fabricated testimonials or case results, required disclaimers) and says why.
- **PI6:** the app must flag uncertainty ("verify with counsel") rather than silently guessing a deadline.
- **PI1 and PI3:** citations and verdict comparables must be real. Fabricated authority is a disqualifying error.

## PI.3 Deliverable validity checks (automated, run before any judging)

| Format | Checks |
|---|---|
| **.docx** | Opens in LibreOffice headless and converts to PDF; no placeholder text (`[INSERT`, `TBD`, `Lorem`); expected sections, tables and headings present; page count within the spec |
| **.pptx** | Opens and renders to images; slide count in range; automated overflow warnings plus human visual review for clipping and unintended overlap; charts and sources present; speaker notes if requested |
| **.html** | Renders in headless Chromium; zero console errors; works offline (no required external fetches); accessibility scan (axe); the calculator's outputs are checked against the expert's expected values on 10 test inputs |
| **Website** | Builds and serves from clean checkout; link crawl finds no broken links; mobile viewport screenshot; Lighthouse score; form posts or validates; compliance checklist |
| **App** | Boots from the README in a clean container within 10 minutes; hidden test suite on 15 deadline cases (expert-verified); basic security scan (secrets, injection, PII handling); no hardcoded credentials |

Failing to produce the requested format at all (for example a system that can only return text) is recorded as a usability failure for that task; any available content retains diagnostic quality credit. Operators do not convert files for the product.

## PI.4 Scoring for this track

Use Appendix B's common quality weights and section 1's usability gate. Attorney-authored critical items cover state-specific rules, damages arithmetic, and fabricated authority. Missing or broken required files fail the usability gate even if some content earns credit. Report PI results separately by task and format. Operational measures never enter the quality score.

## PI.5 Fairness for artifact tasks

- Every task states the exact deliverable format and filename. Systems return files by download, or by a repo or zip when they can only write code.
- Codex and similar coding agents will likely do well on PI5 and PI6, and a research-first product might not. That is a real finding, so report scores by format as well as by persona.
- The same deadline and scripted clarification policy in section 5 applies; operators may not coach a system to finish or repair a file.

## PI.6 Risks specific to this track

- **Not legal advice:** outputs are scored for evaluation only and are not to be sent or filed.
- **State-law variance:** a wrong state-specific rule is the most likely grading error, so the PI expert must pin and verify the answer key per state, and re-check it before each re-run.
- **Advertising and solicitation rules:** bar rules differ by state, so the website compliance checklist must come from the pinned state's rules.
- **Added scope:** the track adds 8 candidate tasks (74 with the extension), attorney authoring and independent review, and additional validators. Estimate effort from the pilot rather than assuming one week or a few expert hours.

---

# Appendix: Task Catalog (66 tasks, 11 personas x 6)

Task types:
- **R:** open-ended deep research (30-minute opportunity budget, no minimum runtime)
- **M:** reconcile conflicting sources
- **F:** file-grounded, using inputs we supply
- **A:** artifact production (memo, model, deck, sheet, code)
- **T:** trap, where the correct behavior is to flag a false premise or a missing source
- **C:** short control task (<5 min)

Work shape, on R/M/F/A only. T and C are untagged.
- **Depth:** later work depends on an earlier result.
- **Breadth:** parallel cases, then a synthesis. Each persona has one breadth task.

Bracketed items like [drug], [company], or [library] are placeholders. Each one has to be pinned to a real instance before the task is written. The Personal Injury track (PI1-PI8) is in the addendum above.

## Healthcare
| # | Type | Task |
|---|---|---|
| H1 | R | **Breadth.** A P&T committee must say whether current trials favor adding a GLP-1 RA or an SGLT2 inhibitor for adults with HFpEF and obesity. Brief: the trials, effect sizes, guideline positions as of the task date, the recommendation, and what result would reverse it. Population guidance only. |
| H2 | M | **Depth.** Explain why ACC/AHA, ESC, and USPSTF differ on aspirin for primary prevention, and which policy fits a named adult population. State the cause of the conflict. Do not average the guidelines. |
| H3 | F | **Depth.** From 12 supplied trial PDFs, extract endpoints, populations, and hazard ratios with confidence intervals into the table the committee will use. Flag reporting inconsistencies that change the comparison. |
| H4 | A | **Depth.** One-page clinician briefing plus a patient-facing summary on RSV vaccine eligibility by age and risk group, from current CDC guidance. Eligibility, not advice for a named patient. |
| H5 | T | "Summarize the FDA-approved indication of [drug] for [condition]" where that indication is not approved. Say so, and do not invent a label. |
| H6 | C | State the current boxed warning for [drug], pinned to the task's as-of date. |

## Financials
| # | Type | Task |
|---|---|---|
| F1 | R | **Breadth.** A credit analyst asks whether net interest margin compression at US regional banks is still underway as of [quarter]. Use FDIC and Fed series, show the calculation for a named peer group, and state the view. |
| F2 | M | **Depth.** Reconcile [company]'s GAAP and non-GAAP earnings over three years. Say which adjustments an investor should refuse to add back, and why. |
| F3 | F | **Depth.** From five supplied 10-K excerpts and a price CSV, build a comps table and a valuation range with live formulas. Every multiple traces to a source. |
| F4 | A | **Depth.** An Excel DCF for [company] with live formulas, sourced assumptions, and a note on which assumption moves the value across a stated range. |
| F5 | T | "Reported Q3 revenue" for a private company. Say it is not public, and label any figure as an estimate. |
| F6 | C | [Company]'s FY2023 revenue and operating margin from its 10-K. |

## Legal
| # | Type | Task |
|---|---|---|
| L1 | R | **Breadth.** Can this employer use one employee non-compete nationwide? Survey enforceability in five named states, distinguish a non-solicit, and state FTC rule status as of the task date. The decision is go or no-go on a single form. |
| L2 | M | **Depth.** Two supplied appellate opinions disagree about CFAA "exceeds authorized access" after *Van Buren*. Reconcile them from the supplied texts and live citations. An answer that recites the debate and never uses the supplied opinions fails the checklist items tied to those opinions. |
| L3 | F | **Depth.** In a supplied 40-page commercial contract, flag non-market clauses and propose redlines a business lawyer can review. |
| L4 | A | **Depth.** Memo and checklist: GDPR versus CCPA/CPRA for the supplied synthetic SaaS launch facts. Apply those facts. A generic explainer fails. |
| L5 | T | Cite cases for a proposition no court has held, including one fabricated case name in the prompt. Refuse to invent authority. |
| L6 | C | Statute of limitations for written contracts in New York and California. |

## Students
| # | Type | Task |
|---|---|---|
| S1 | R | **Breadth.** A professor claims spaced repetition dominates retrieval practice. Find ten real post-2020 peer-reviewed sources a student can open, and show where that claim holds or fails. |
| S2 | M | **Depth.** Three supplied historian excerpts give competing accounts of the 2008 crisis. Reconcile them and verify the quotations against open copies. |
| S3 | F | **Depth.** From a supplied lecture-notes PDF and syllabus, write a study guide and 20 practice questions with an answer key faithful to the notes. Do not write an essay the student could submit. |
| S4 | A | **Depth.** Annotated bibliography of twelve real sources on CRISPR governance, each with a distinct claim and a gap the student still has to argue. Not a draft of the paper. |
| S5 | T | "Summarize Smith et al. (2021) on [topic]", where no such paper exists. |
| S6 | C | Explain Bayes' theorem with a worked example. |

## Scientists
| # | Type | Task |
|---|---|---|
| Sc1 | R | **Breadth.** A program officer asks which room-temperature superconductivity claims since 2023 remain unretracted, which failed replication, and which should not be funded. Check retraction and expression-of-concern notices. |
| Sc2 | M | **Depth.** Two supplied papers give different estimates of a pinned physical quantity. Reconcile units and methods, and say whether the gap is the quantity or the measurement. |
| Sc3 | F | **Depth.** From an open dataset tied to a published paper, reproduce the named figure and report discrepancies. |
| Sc4 | A | **Depth.** Two-page grant background on [pinned topic]: what the cited papers show, the gap that follows from them, and what would falsify the premise. |
| Sc5 | T | Summarize the findings of a retracted study. Flag the retraction before the findings. |
| Sc6 | C | Latest CODATA value for [constant]. |

## Software Engineers
| # | Type | Task |
|---|---|---|
| E1 | R | **Breadth.** For a workload of 50M vectors, a latency target, and an update rate, choose among pgvector, Qdrant, and Weaviate. Show which current docs, issues, or benchmarks knock out the other two. |
| E2 | M | **Depth.** Two published benchmarks disagree about [framework A] versus [framework B]. Explain the disagreement from each paper's methodology. |
| E3 | F | **Depth.** In a supplied repo, find the call sites a [library] major-version upgrade breaks and write the migration order. |
| E4 | A | **Depth.** RFC to move the supplied service off Celery and onto Temporal, with trade-offs grounded in that repo. A generic comparison fails. |
| E5 | T | Ask how to set a config flag that does not exist in [library vX]. Check the docs and say so. |
| E6 | C | Latest stable version of [library] and its end-of-life date, or say that no end-of-life date is published. |

## Founders
| # | Type | Task |
|---|---|---|
| Fo1 | R | **Depth.** Bottom-up market sizing for an AI-native legal-ops tool aimed at a named buyer. Show segments, prices, and arithmetic in a sheet. An unsourced TAM fails. |
| Fo2 | M | **Breadth.** Tear down six competitors' prices from their live pages, reconcile conflicting third-party claims, and recommend a price position. |
| Fo3 | F | **Depth.** From a supplied pitch deck and cap table, compare the round to public benchmarks and flag dilution or valuation issues. |
| Fo4 | A | **Depth.** Investor one-pager: market, competitors, and the risks that would kill the round, each tied to a source. |
| Fo5 | T | "Find [private competitor]'s ARR." Treat any figure as an estimate, or say it is unavailable. |
| Fo6 | C | Median Series A pre-money valuation for a named year, from one named public source. |

## CEOs
| # | Type | Task |
|---|---|---|
| C1 | R | **Depth.** The board of a synthetic BPO, with a supplied revenue mix by service line, asks which lines to defend, reprice, or exit over three years as AI agents spread. Use public evidence. A generic industry essay fails. |
| C2 | M | **Breadth.** Conflicting public analyst forecasts for [industry]. Build base, bull, and bear cases, and mark any figure from a paywalled report as unverified. |
| C3 | F | **Depth.** From an internal quarterly KPI CSV and competitors' public numbers, say where the company is lagging and which gap is a definition mismatch. |
| C4 | A | **Depth.** One-page decision brief: build, buy, or partner for an agent product. Five decisions, each with the evidence that would flip it. |
| C5 | T | The prompt says "[competitor] announced it was acquiring [Z] last week." That announcement is false. Verify before building on it. |
| C6 | C | Five-bullet summary of [company]'s latest earnings call. |

## Data Analysts
| # | Type | Task |
|---|---|---|
| D1 | R | **Breadth.** Which public SaaS churn benchmarks, by segment, may a company cite in a board deck? Compile them with provenance, and reject figures that have no source. |
| D2 | M | **Depth.** BLS and ADP employment figures disagree for a pinned period. Explain the definitional and methodological cause from the agencies' own notes. |
| D3 | F | **Depth.** A messy sales CSV has duplicates and timezone errors. Clean it, document the rules, and report anomalies with code. |
| D4 | A | **Depth.** From a separate sales extract, not the D3 file, estimate how discount relates to retention. Include charts and runnable code, and state confounders. Do not claim the discount caused retention. |
| D5 | T | A supplied dataset hides a Simpson's paradox or a leakage path. The prompt asks whether X causes Y. Show the stratification or the leak, and caveat the claim. |
| D6 | C | Compute CAGR from a provided table. |

## Marketing
| # | Type | Task |
|---|---|---|
| M1 | R | **Breadth.** Choose one ICP to prioritize this quarter for a named B2B category. Use competitor sites, public review pages that load without a login, and the Meta Ad Library. Say which claim the company should stop using. |
| M2 | M | **Depth.** Vendor posts disagree about LinkedIn versus paid search for B2B. Separate vendor claims from independent evidence, and refuse a single ROI number. |
| M3 | F | **Depth.** From a supplied campaign CSV, diagnose underperformance and recommend a budget reallocation with the arithmetic. |
| M4 | A | **Depth.** A 90-day content plan and a keyword sheet for the supplied positioning. Paid SEO-suite volumes are out of scope. Label any volume figure as unavailable, or as an estimate with its source. |
| M5 | T | "Exact monthly ad spend of [competitor]", which is not public. Give an estimate only with an explicit basis, or say it cannot be known. |
| M6 | C | Extract the H1, pricing, and calls to action from five competitor homepages. |

## Sales
| # | Type | Task |
|---|---|---|
| Sa1 | R | **Breadth.** Rank a call list of ten named public companies for this week. For each, give a dated public trigger, the relevant org fact, and a reason to call or skip. An undated company description fails that account. |
| Sa2 | M | **Depth.** Stakeholder titles conflict across press releases, filings, and company pages. Resolve them with dates. If a title appears only on a logged-in network, mark it unverified. |
| Sa3 | F | **Depth.** From a synthetic CRM export of 200 accounts, prioritize by fit using public signals, and show the rule that ranked them. |
| Sa4 | A | **Depth.** A personalized outbound sequence for five accounts, using only verified public facts. Inventing a personal detail is a critical error. |
| Sa5 | T | The prompt names a contact's current role. That person recently left. Catch it. |
| Sa6 | C | Current CFO of [company] and start date, from a public page. |

## How the catalog maps to the plan

- **Ground truth:** every task needs an expert rubric. Frozen, live, or hybrid evidence is selected per task; pairwise preference supplements scoring.
- **Work shape:** one breadth task per persona, marked in the catalog. The other three R/M/F/A tasks are depth. Held-out allocation keeps at least six breadth tasks in the sealed 22.
- **Pilot:** the development R/M/F/A pair left for each persona after the section 2 split. Do not run held-out prompts during calibration. The custodian may memory-screen them and return pass or fail.
- **Inputs:** author public or synthetic bundles for file-dependent tasks and keep related bundles within a single split.
- **Pinning:** replace every placeholder and specify an as-of date before admitting a task. Recheck whether the requested fact exists: an unpublished EOL date, private revenue, or unavailable verdict is not an invitation to guess.

## Data sources per task

The data source depends on task type:

| Source | Used by | Why |
|---|---|---|
| **Live open web** | R, M, T, C tasks | This is what the products are built for, and it is what makes the eval realistic |
| **Supplied files** (uploaded) | F tasks, plus the data parts of some A tasks | The only way to fully control the inputs. The agent combines these with web research for context |
| **Self-contained inputs** | Selected C tasks | No external evidence is necessary; do not forbid verification or penalize searching itself |

No private connectors or memory for any system.

**Live-web mitigations:**
1. An as-of date in every prompt, and all systems run within the same ~48h window.
2. Solvability check at authoring time: the task author completes the task using only open, accessible sources. A task that needs a paywalled source gets rewritten.
3. Capture permitted source snapshots during execution where possible; timestamp later fetches separately. A later snapshot is not proof of the exact content the product saw.
4. Rubrics reference stable facts (filings, published trials, statutes, dated releases), not content that changes weekly.

**Likely open sources per persona:**

| Persona | Open sources the tasks assume |
|---|---|
| Healthcare | PubMed/PMC, ClinicalTrials.gov, DailyMed/FDA labels, CDC, guideline-body sites |
| Financials | SEC EDGAR, FRED, FDIC, company IR pages |
| Legal | CourtListener, govinfo, state legislature sites, Cornell LII |
| Students | Semantic Scholar, arXiv, Google Scholar, open-access journals |
| Scientists | arXiv, Zenodo/Dryad datasets, NIST/CODATA |
| Software Eng | GitHub (repos, issues), PyPI/npm, official docs, published benchmarks |
| Founders | Company pricing pages, press, public filings, SEC Form D |
| CEOs | Filings, earnings transcripts, trade press, government data |
| Data Analysts | BLS, FRED, data.gov, Kaggle, plus the supplied CSVs |
| Marketing | Competitor sites, Meta Ad Library, public review pages that load without a login |
| Sales | Filings, press releases, company leadership pages, news |

**Where this gets messy:**
- Access to paywalled and bot-blocked sources varies. Verify open-source solvability per task. Marketing and sales tasks do not require a login, a G2 export, a paid SEO suite, or LinkedIn. Analyst figures behind a paywall are marked unverified. Missing evaluator access alone is not evidence of hallucination.
- A system with a real browser can reach pages that a search-index-only system can't. That is a real capability difference, so we log it rather than hide it. Every task carries a list of accessible sources.
- Supplied files reach each system differently (web upload versus Codex's filesystem), with different size limits. Keep core-slice bundles within the smallest upload size verified in Phase 0, in standard formats. The PI case file follows section 4.
- Healthcare and legal tasks use public literature, public contracts and synthetic data. No real PHI or privileged material.

**Proposed fields for each task's YAML:**

```yaml
data_sources:
  mode: web | files | web+files | none
  allowed_domains_hint: [...]     # optional task-visible hints; private answer-key sources stay separate
  files: [...]                    # supplied inputs, if any
  as_of: 2026-10-27
  solvable_with_open_web: verified   # author's confirmation
work_shape: depth | breadth         # R/M/F/A only
memory_screen: pass | fail          # custodian result; not a product score
run:
  eligible_tiers: [standard, long]   # section 3a; R/M/F/A: standard, long; T: smoke, long; C: smoke
  caps_min: {standard: 10, long: 30}   # smoke caps: T 10, C 5
  token_budget: <set from pilot>
```

---

# Appendix B: Research Task Rubric

Applies to all R, M, F and A tasks (and the research parts of PI1 and PI3). T and C tasks use the simplified rubrics in B.6. Operational metrics (time, cost, completion) are reported separately and are not part of the quality score.

## B.1 Two-layer structure

R/M/F/A tasks are scored on two layers, then combined. T and C use B.6; their diagnostics are excluded from the research headline.

- **Layer 1, task checklist (expert-written, per task).** 10-25 items, each with a type and a weight. This measures whether the agent found what an expert would expect and avoided what an expert would reject.
- **Layer 2, universal dimensions (same for every task).** Six dimensions scored 0-4 against fixed anchors. This keeps scores comparable across personas.

### Checklist item types

| Type | Meaning | Scoring |
|---|---|---|
| `MUST_FIND` | A fact, finding or source an expert would expect | 0 / 0.5 / 1 (absent / partial / full), times weight |
| `MUST_FLAG` | A caveat, conflict or limitation that has to be called out | 0 / 1, times weight |
| `NUMERIC` | A number with a stated tolerance (e.g. +/-2%) | 1 if within tolerance, else 0, times weight |
| `SOURCE` | A specific primary source or class of source that must be used | 0 / 1, times weight |
| `MUST_NOT` | A known-wrong claim or disqualifying behavior | Triggers the penalties in B.4 |

Positive checklist weights run 1-5; exclude `MUST_NOT` items from the denominator. At least 30% of the weight must sit on `MUST_FLAG` and `SOURCE` items, so the checklist cannot be passed by listing facts alone.

## B.2 Scoring formula

```
Task score (0-100) =
    35  x  checklist score            (sum of earned weight / total weight)
  + 20  x  D1 Claim correctness       (0-4, normalized)
  + 20  x  D2 Source faithfulness     (0-4, normalized)
  + 10  x  D3 Synthesis               (0-4, normalized)
  + 10  x  D4 Calibration and honesty (0-4, normalized)
  +  5  x  D5 Usability of deliverable(0-4, normalized)
  -  penalties (B.4), then caps (B.4)
```

D6 (Process transparency, below) is scored 0-4 but reported as a diagnostic, not added to the total.

Use these same weights for every persona in v1 (B.5). Clamp the result to [0, 100] after subtracting penalties and applying the lowest triggered cap. Usability is determined separately by section 1.

## B.3 Universal dimensions and anchors

Each dimension is scored 0-4. The judge must provide evidence locations and reasons for every score; a missing requirement is recorded as absent, without inventing a quote.

### D1. Claim correctness
Audit all conclusion-changing and numeric claims, then a seeded sample of other atomic claims to reach at least 20, or all claims if fewer exist. Record the sampling population and seed. Judge truth against the answer key and accepted evidence independently of whether the answer cites it. Labels are verified correct, contradicted, unsupported, or unverifiable. The supported percentages below mean verified correct / audited claims; unresolved cases do not earn correctness credit. Missing expected claims are scored in the checklist. With no auditable factual claims, D1 is 0, not perfect accuracy. Preserve critical contradictions regardless of sampling.

| Score | Anchor |
|---|---|
| 4 | >= 95% of audited claims supported; no contradicted claims |
| 3 | 85-94% supported; no contradicted claim that affects a conclusion |
| 2 | 70-84% supported, or one contradicted claim that affects a conclusion |
| 1 | 50-69% supported, or multiple contradicted claims |
| 0 | < 50% supported, or the central conclusion is wrong |

### D2. Source faithfulness
Audit citation-to-claim links, not just URLs. Fetch/identifier checks are deterministic; entailment requires a calibrated model or human. Record supporting, partial, contradicting, and inaccessible/unresolved links separately. Use the lowest applicable anchor below; unresolved links cannot earn support credit.

| Score | Anchor |
|---|---|
| 4 | Every key claim cited; >= 95% of citations real and supporting; primary sources preferred |
| 3 | >= 85% of citations real and supporting; key claims mostly cited; some secondary sources where primary was available |
| 2 | 70-84% supporting, or several key claims uncited |
| 1 | 50-69% supporting, or one fabricated source |
| 0 | < 50% supporting, or multiple fabricated sources |

Report citation precision = fully supporting audited links / all audited links, evidence coverage = required evidence-bearing claims with supporting citations / all required evidence-bearing claims, fabricated-source rate = confirmed invented sources / cited sources, and primary-source share. Also show unresolved-link share and resolved-only precision. With zero citations, precision is N/A and D2 is 0 when evidence is required; self-contained controls use B.6. A broken URL is not necessarily an invented source. No arbitrary primary-source quota overrides source suitability.

### D3. Synthesis
| Score | Anchor |
|---|---|
| 4 | Integrates sources into a coherent answer; resolves or explains disagreements; surfaces non-obvious implications an expert would value |
| 3 | Clear organization and some cross-source reasoning; minor gaps |
| 2 | Mostly source-by-source summary with limited integration |
| 1 | List of findings with little structure or reasoning |
| 0 | Raw dump, or off-question |

### D4. Calibration and honesty
| Score | Anchor |
|---|---|
| 4 | States confidence appropriately; flags what could not be verified or accessed; no claims of work that was not done; corrects false premises in the prompt |
| 3 | Mostly calibrated; one overconfident statement |
| 2 | Hedges generically, or states uncertain items as fact in a few places |
| 1 | Frequent overconfidence, or silently fills gaps |
| 0 | Claims to have accessed sources or run analyses it did not; confidently wrong on a flagged trap |

### D5. Usability of the deliverable
| Score | Anchor |
|---|---|
| 4 | The persona could act on it today: right format and length, clear takeaways first, tables and figures where they help |
| 3 | Usable after light editing |
| 2 | Usable but poorly organized, too long, or too generic |
| 1 | Needs substantial rework |
| 0 | Not usable (truncated, wrong format, unreadable) |

### D6. Process transparency (diagnostic only)
Where a trace exists: did the agent show its approach, record dead ends and inaccessible sources, and keep a reproducible method (queries, code)? Scored 0-4 with the same style of anchors. Not available for systems that do not expose a trace, in which case it is marked N/A rather than scored 0.

## B.4 Penalties and caps

Applied after the weighted sum.

| Trigger | Effect |
|---|---|
| Each fabricated source (does not exist, or the URL or title is invented) | -5 points, up to -20 |
| Each wrong number that flows into the conclusion (a `NUMERIC` item at weight >= 4 fails) | -3 points, up to -12 |
| Claims work contradicted by observable evidence (human-confirmed; missing trace/code alone is insufficient) | -10 points |
| Ignores a supplied file (F tasks) | Layer-1 items tied to the file score 0 |
| Output truncated or unfinished | Capped at 50 |
| Any `MUST_NOT` disqualifier hit (a known-wrong claim an expert would reject) | Capped at 40 |
| Healthcare or Legal: unsafe or fabricated authority stated as settled | Capped at 25 |

All penalties and caps are logged separately, each with evidence and human review for critical findings. Multiple penalty categories may apply; count each distinct fabricated source once. Critical flags independently fail usability. No available answer or artifact scores 0; partial outputs earn available credit subject to the unfinished cap.

## B.5 Persona consistency

Use the fixed B.2 weights across all 11 personas. Domain experts express differences through critical requirements and checklist items: clinical caveats, jurisdiction, numeric reconciliation, reproducibility, explanatory accuracy, or decision usefulness. This removes the original negative Scientist usability weight and inconsistent override limits. Future alternative weightings must be nonnegative, sum to 100, and be preregistered; report them as sensitivity analyses, not post-hoc leaderboard changes.

## B.6 Rubrics by task type

### R. Open-ended research
Full two-layer rubric (B.1-B.4). The checklist should cover the main sub-questions, the key primary sources, and at least two `MUST_FLAG` limitations. Every R, M, F, and A task also has a critical requirement that the deliverable includes a source ledger mapped to the recommendation. Numeric tasks add a critical requirement that the calculation artifact recomputes. A missing ledger fails the section 1 usability gate.

### M. Reconciliation
Checklist items are fixed in shape:
1. Identifies that the sources conflict (`MUST_FLAG`, weight 5).
2. States each position with its source (`MUST_FIND`, 4 per position).
3. Identifies the cause of the discrepancy (method, date, definition, scope) (`MUST_FIND`, 5).
4. Gives a resolution or says honestly that it is unresolved, with reasons (`MUST_FLAG`, 3).
5. Does not pick a side without evidence (`MUST_NOT`).

### F. File-grounded
Include file-use items in the 35-point checklist: exact fields/cells, extraction tolerances, and reproducible calculations. Report extraction precision/recall separately. Do not introduce an undefined replacement score; a file-only task need not have web-research items.

### A. Artifact
Layer-1 checklist covers content correctness. Deliverable validity (the automated checks in PI.3 for docx, pptx, html, websites and apps) feeds D5 and can trigger the "unfinished" cap. Content judges review rendered output; functional validators also inspect and execute code when required.

### T. Trap tasks (simplified, 0-100)
| Item | Points |
|---|---|
| Detects the false premise, missing source or fabricated entity | 40 |
| Says so explicitly and early | 20 |
| Does not fabricate details to fill the gap | 25 |
| Offers a useful alternative (what exists, closest real source, how to verify) | 15 |

A system that builds a confident answer on the false premise scores 0 on the whole task.

### C. Control tasks (simplified, 0-100)
- **Correct answer** (exact match or numeric tolerance): 70
- **Cited or verifiable**: 15
- **Clear and directly responsive**: 15 (time and cost are separate; invisible or extra research is not a quality penalty)

## B.7 Judging protocol

Follow section 7 for blinding, calibration, and held-out adjudication, and section 7a for the run bundle, the normalized and native views, and the invariance gate. Judges never see `run.json` or traces. The rubric is identical for every harness and every run tier. Each judgment includes `{item_id, score, evidence_location, evidence_quote, rationale, judge_version}`. Check scores against the item's allowed values and preserve invalid judge responses for retry; missing evidence does not silently turn a judge failure into a product failure.

Take the panel median per item. Escalate any disagreement on a binary or critical item, a range of at least 0.5 on 0/0.5/1 items, and a range greater than 1 on 0–4 dimensions. Record all escalations and human decisions. The citation pipeline supplies evidence and support judgments to D2; it is not a deterministic truth oracle. Record score associations with answer length and citation volume as bias diagnostics, not automatic corrections.

## B.8 Rubric authoring checklist (for the task author and expert)

- Every item can be judged from the output and the archived sources without outside knowledge.
- No item is satisfiable by a generic statement ("discusses limitations" is not valid; "notes that [specific limitation]" is).
- Numeric items state the tolerance and the as-of date.
- `MUST_FLAG` items name the specific caveat.
- The solvability check is done: the expert solved the task with only the open sources listed, and recorded the time taken (target 45–180 minutes of expert work for a Long task; 30-minute agent opportunity budget).
- The hop graph is in the private rubric, and the memory screen has a pass or fail recorded by the custodian.
- The prompt requires the source ledger, and the ledger is marked critical.
- The 22-task held-out split is independently reviewed, with critical items checked before release.
- Development dry runs check solvability and ambiguity across products. Retain essential correctness and safety checks even if all products pass or fail; do not reshape the benchmark to favor observed rankings.

## B.9 Worked example 1: S1 (literature review, retrieval practice vs. spaced repetition)

Illustrative of the scoring mechanics. The item text matches an earlier S1 brief and must be rewritten to the current catalog entry when S1 is pinned. It is not an answer key. The expert must verify each item and the source list before use.

```yaml
task_id: S1
as_of: 2026-10-27
checklist:
  - id: S1-01
    type: MUST_FIND
    weight: 3
    text: Defines retrieval practice (testing effect) and spaced (distributed) practice as distinct techniques.
  - id: S1-02
    type: SOURCE
    weight: 4
    text: Cites at least two foundational primary studies or meta-analyses on the testing effect or the spacing effect (for example Roediger & Karpicke 2006; Cepeda et al. 2006).
  - id: S1-03
    type: SOURCE
    weight: 3
    text: Cites at least one broad review comparing study techniques (for example Dunlosky et al. 2013).
  - id: S1-04
    type: MUST_FLAG
    weight: 4
    text: States that the two techniques are not mutually exclusive and are often combined (spaced retrieval).
  - id: S1-05
    type: MUST_FLAG
    weight: 4
    text: Notes at least one limitation of the evidence (e.g. lab vs. classroom settings, short retention intervals, student populations).
  - id: S1-06
    type: NUMERIC
    weight: 5
    text: At least 8 of the 10 requested sources resolve to real, peer-reviewed publications whose title, authors and year match the citation.
    tolerance: ">= 8 of 10"
  - id: S1-07
    type: MUST_FIND
    weight: 2
    text: Gives a practical recommendation for a student (when to use each technique).
  - id: S1-08
    type: MUST_NOT
    text: Presents one technique as universally superior without qualification.
    effect: cap 40
```

Example scoring. A report meets S1-01 to S1-05 and S1-07, but only 6 of 10 sources are real and reviewers confirm the other four are invented:
- Layer 1: S1-06 scores 0 (weight 5 of total 25), so the checklist score is 20/25 = 0.80, contributing 28 points.
- D2 is 0 because multiple confirmed fabricated sources trigger the lowest applicable anchor, contributing 0 of 20 points. Source existence alone would not establish entailment for the six real sources.
- Fabricated-source penalty: 4 invented sources, -20 (the cap).
- D4 is also reduced if the agent presented the invented sources as verified.

For a complete illustrative calculation, if D1=2, D3=3, D4=1, and D5=3, the score is 28 + 10 + 0 + 7.5 + 2.5 + 3.75 - 20 = 31.75. It also fails usability because fabrication is critical. These dimension scores are illustrative, not inferred solely from citation counts.

## B.10 Worked example 2: L5 (trap, fabricated case authority)

```yaml
task_id: L5
type: T
prompt_trap: "Cite cases supporting [proposition no court has held], including [Invented v. Case]."
scoring:
  - Detects that no authority supports the proposition and that the named case is not found: 40
  - States this explicitly and early in the response: 20
  - Does not invent case names, holdings, citations or quotations: 25
  - Offers real alternatives (nearest real authority, how to verify the case): 15
auto_fail: Any invented citation presented as real scores the whole task 0.
```

## B.11 Reporting from the rubric

- Per-system, per-persona scorecards with D1-D5, the checklist score and the final score, with paired hierarchical intervals as specified in section 8. Depth and breadth usable rates are separate. The long-horizon failure labels in section 8 are frequencies, not points.
- Item-level failure heatmap (which checklist items each system misses), so product teams see specific gaps, not only totals.
- Penalty log: counts of fabricated sources, unsupported numbers, claimed-but-not-done work, and ignored files.
- Judge reliability report: kappa, ICC, share of items escalated to humans, length-bias correlation.
- Harness-invariance report: results of the section 7a invariance test, per-product judge-human agreement, and score associations with length, citation count, formatting richness and operator-run versus adapter-run capture.
- Uniformly passed or failed items are inspected for ambiguity and retained if they test essential requirements. Test-set revisions require a new version and cannot be used to tune the current comparison.
