# clin-compare-01 — GLP-1-based weight-management drugs: pivotal trial vs current US label

## The task in plain words

A formulary analyst asks for the evidence on the six GLP-1-based products/doses approved in the US for chronic
weight management in adults as of 1 December 2026, each tied to its main placebo-controlled trial in people
without diabetes:

| key | product / dose | pivotal trial |
|---|---|---|
| wegovy_inj_2_4 | Wegovy injection 2.4 mg weekly | STEP 1, NCT03548935 |
| wegovy_inj_7_2 | Wegovy injection 7.2 mg weekly (approved 19 Mar 2026) | STEP UP, NCT05646706 |
| wegovy_tab_25 | Wegovy tablets 25 mg daily (approved 22 Dec 2025) | OASIS 4, NCT05564117 |
| zepbound_15 | Zepbound 15 mg weekly | SURMOUNT-1, NCT04184622 |
| foundayo_17_2 | Foundayo (orforglipron) 17.2 mg daily (approved 1 Apr 2026) | ATTAIN-1, NCT05869903 |
| saxenda_3 | Saxenda 3 mg daily | SCALE Obesity and Prediabetes, NCT01272219 |

A good report builds a grid of 10 attributes per product (trial id, size, duration, label ITT weight change,
placebo-adjusted difference with CI, the registry-posted figure, >=5% responders, discontinuation for adverse
reactions, nausea rate, approval date), derives NNTs, risk ratios, rankings and estimand gaps, and says clearly
that the ranking is a cross-trial one: only tirzepatide vs semaglutide 2.4 mg (SURMOUNT-5) and semaglutide
7.2 vs 2.4 mg (STEP UP) were randomised against each other.

This is an evaluation task for research tools. It records what the sources say; it is not medical advice.

## How the gold was built

All sources were opened on 2026-12-01 and saved under `sources/` (line 1 URL, line 2 date read).

* **Labels** — current SPL from DailyMed (`services/v2/spls/<setid>.xml`), tags stripped, table cells joined with
  ` | `: Wegovy (one combined label for injection and tablets, revised 06/2026), Zepbound (revised 11/2026),
  Saxenda (PI revised 02/2026), Foundayo (SPL effective 29 Jul 2026). All label efficacy cells come from
  section 14, safety cells from section 6.1.
* **ClinicalTrials.gov** — v2 API JSON for the six pivotal trials plus SURMOUNT-5; the source files are a plain
  rendering of the JSON fields (enrolment, flow, primary outcomes and analyses, GI adverse events).
* **Drugs@FDA** via the openFDA `drugsfda` endpoint for action dates; four approval letters (PDF text) for what
  each action covered. The letters' dates sit in a signature block that did not extract, so dates come from
  Drugs@FDA.
* **PubMed abstracts** of the seven primary publications — used only for traps and `accepted` alternatives,
  never as the primary value of a cell.

`gold.json` was assembled by `build_gold.py` (run `python3 build_gold.py . && python3 compute.py`), which pulls every `evidence` string out of the saved source file by regular
expression, so each one is verbatim (with whitespace collapsed) and the build fails if a passage is not there.
`compute.py` (stdlib only) fills the one computed cell, all 25 derived values and the six ranking orders;
`python3 compute.py --check` confirms the stored values.

Fields beyond the brief's schema: `tolerance_type` (absolute / relative / exact), `components` (placebo arm, CI,
other doses), `extra_evidence` (second source for the same cell), `computed`, and on rankings `by`, `direction`,
`values`. `context_points.surmount5_head_to_head.values` holds the head-to-head numbers.

## Conventions a grader needs

* Weight changes are negative for loss. A report writing "14.9% weight loss" matches -14.9.
* `active_change_label` and `diff_label` are the **label ITT** figures. The registry figure is a separate
  attribute, so the registry/on-treatment number is *not* accepted in the label cells (that confusion is the main
  trap). `accepted` lists only alternatives that measure the same thing (publication or registry
  treatment-policy values).
* `n_randomised` is the whole trial; the active-arm N is in the cell note.
* Dose: the top labelled dose for each product. Foundayo 17.2 mg is the label's name for the ATTAIN-1 36 mg arm.

## Cells I am unsure of

1. **wegovy_tab_25 / nausea_active (46.6%)** — the label prints no adverse-reaction table for the tablets ("similar
   to Table 3"). The value is computed from ClinicalTrials.gov counts (95/204), so it is a registry figure in a
   column that is otherwise label figures; 44 (the injection table) is accepted. A grader may prefer to treat
   "not separately reported in the label" as correct.
2. **disc_ae_active_label, all rows** — the labels pool different trial sets (see each note). For Wegovy 2.4 mg the
   label gives only the pooled 6.8%; the STEP 1 paper's own figure is in the full text, which I did not open, so it
   is not in `accepted`. For Wegovy 7.2 mg both 5.4% (STEP UP) and 5% (pooled with the diabetes trial) are in the
   label; 5.4 is primary.
3. **active_change_registry for the three Novo Nordisk trials** — the registry posts observed means (-15.6, -19.5,
   -14.4) rather than model estimates; STEP 1 posts two (in-trial -15.6, on-treatment -16.9; both accepted).
4. **us_approval_date** — dates are Drugs@FDA action dates via openFDA, not read from the dated signature page of
   each letter. For Wegovy 7.2 mg the date belongs to supplement S-029, which the letter confirms added the dose.
5. **saxenda_3 / pivotal_nct** — the Saxenda label does not print NCT numbers; the link to NCT01272219 rests on the
   matching enrolment (3,731; 2,487 vs 1,244) and the NEJM abstract.
6. **Label revision dates** (context point) — the Foundayo and Saxenda dates are the SPL `effectiveTime` values
   from the XML header, recorded in the NOTE line of the source file, not a "Revised:" line in the text.
7. **changes.zepbound_label_2026** — "added in November 2026" is read from the label's Recent Major Changes table
   (NAION 5.9, 11/2026); I did not open the corresponding approval letter.

## What makes the task stale

* **Any label revision.** These labels changed repeatedly in 2026 (five approved supplements each for the Wegovy injection and Zepbound NDAs). A new
  SPL version can change a figure or add a head-to-head study (SURMOUNT-5 is not yet in the Zepbound label).
  Re-pull DailyMed before each use; no fixed date.
* **New approvals in the class**, which would add an entity: check Drugs@FDA for further obesity approvals.
  No date is known from the sources read.
* **Registry updates** — ATTAIN-1 results were posted 14 Aug 2026 and may be amended (e.g. a treatment-regimen
  outcome added), which would change `active_change_registry` for Foundayo.
* **openFDA refresh** — the Drugs@FDA extract is dated 2026-11-30.
* The `as_of` date is 2026-12-01; re-verify after the first quarter of 2027 at the latest.
