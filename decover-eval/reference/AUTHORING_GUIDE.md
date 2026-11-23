# Authoring guide — tasks, answer keys and checklists

For the data contractor, the attorney and anyone adding a task. A task is only as good as its answer key: an expert must be able to solve it from the allowed sources, and every checklist item must be judgeable from the deliverable alone.

## 1. What a finished task contains

- **Task file** (`tasks/suite-v1/<id>.yaml`): family, persona, type (R/M/F/A/T/C), work shape, input mode, deliverable format, as-of date, cap, the exact prompt (with the standard suffix in `TASK_SUITE.md §1`), input files with hashes, scripted clarification replies, tags.
- **Rubric** (`<id>.rubric.yaml`): 10–25 checklist items, a hop graph (depth: ≥ 4 dependent steps; breadth: ≥ 6 parallel units + a synthesis step), the answer key with evidence (URL or file + page + quoted passage) and numeric tolerances, critical items, the expert's solving time, sign-off names.
- **Held-out tasks** have the same content but live only in the custodian store and are written there directly (never in the repo, chat, e-mail or shared drives).

## 2. Steps

1. **Pin every placeholder** (`[State]`, `[company]`, `[drug]` …) to a real instance and set the as-of date. Re-check the requested fact exists: an unpublished date, private revenue or unapproved indication is a trap task, not a guess.
2. **Solve it yourself** from the allowed sources only (open web pages that load without a login, plus the supplied files). Record minutes taken (target 45–180 minutes for deep tasks; a few lookups means it is a control).
3. **Write the answer key**: each material fact with its locator and the exact supporting passage; each number with its tolerance and as-of date.
4. **Write the checklist** from the answer key:
   - `MUST_FIND` facts an expert expects; `MUST_FLAG` named caveats or conflicts; `NUMERIC` with tolerance; `SOURCE` specific primary sources or source classes; `MUST_NOT` known-wrong claims or disqualifying behaviour.
   - Weights 1–5; at least 30% of the weight on `MUST_FLAG` + `SOURCE`; at least one item marked **critical**; the source ledger item is critical for R/M/F/A.
   - No generic items ("discusses limitations" is invalid; "notes that the trial excluded patients over 75" is valid).
   - Every item judgeable from the deliverable and the archived sources without outside knowledge.
5. **Second review** of the critical items by another person (the attorney for legal tasks).
6. **Sign off**: names and date in the rubric; `status: signed_off`.

## 3. Synthetic material

- Invented companies and people only; search each name to confirm it does not match a real company or person in that field. Use `.example`-style e-mail domains.
- Never use real client, personal, medical or privileged data. Medical records, CRM rows and case files are invented from scratch.
- Plant the facts the rubric tests (deviations, date conflicts, errors) deliberately and list them in the answer key.
- Scanned documents: render the page to an image PDF so systems must read it (OCR path).
- Keep each bundle's manifest (file names, hashes, what is planted where).

## 4. Open-set tasks (prospecting, live competitive intelligence)

- Freeze a **seed list** within 48 hours before the campaign block: ≥ 10 units that clearly qualify as of the as-of date, each with its evidence.
- Write the **checkable fit criteria** (size band, industry, geography, trigger window) so a verifier can confirm any unit a system proposes, not only seed units.

## 5. Live tasks

- Re-check the answer key within 48 hours before each campaign block; record changes as a new rubric version, never by editing an active one.

## 6. Done checklist

- [ ] placeholders pinned, as-of date set
- [ ] solved from allowed sources; minutes recorded
- [ ] answer key with locators, passages, tolerances
- [ ] 10–25 items; ≥ 30% weight on `MUST_FLAG` + `SOURCE`; ≥ 1 critical; ledger item critical
- [ ] synthetic names checked; no real private data
- [ ] second review of critical items; sign-off recorded
- [ ] `cueval suite validate` passes
