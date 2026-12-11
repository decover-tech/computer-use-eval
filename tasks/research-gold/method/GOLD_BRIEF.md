# Brief: write the question and gold buckets for one research-gold topic

You build the answer key (gold) for one topic of a research benchmark comparing deep-research products (Decover, ChatGPT, Claude, Perplexity). A wrong gold point becomes a wrong public claim about a product, so accuracy beats speed.

Repo: /Users/raj/Decover_AI/Repos/computer-use-eval . Topic folder: tasks/research-gold/<TOPIC>/ . Python: ~/.cueval/venv/bin/python .

## Method
Primary sources were fetched and frozen; three model families extracted facts with verbatim quotes; facts all three agree on are in 4-facts/agreed.json with an id `gid`. You write the question from the evidence (question last), then the buckets.

## Reference example (approved): copy its structure exactly
tasks/research-gold/cyber-resilience-act/6-question/QUESTION.txt, gold.json, GOLD.md and cyber-resilience-act/5-map/map.json.
Read harness/compare/buckets.py: it is the grader; every field it reads must exist with the same name and shape (gold.T/N/C/F/R/U, quality.reader_profile, quality.reader_tasks[{task,answer,from}], quality.deliverable_spec; importance critical/important/minor). T items carry id, part, importance, skills, gid, statement, quote, source, read_url, source_title, source_kind, found_by (from 3-pack/index.csv for the fact's doc).

## Inputs you may read
- <TOPIC>/TOPIC.md (scope, facets, as-of date)
- 4-facts/agreed.json (the gold base); 4-facts/queue.json (2 of 3 models: a lead only; cannot become a T fact)
- 3-pack/evidence/<doc>.txt (primary sources; header gives URL/TITLE/ISSUER/DATE/KIND), 3-pack/index.csv
- 3-pack/negative/ (secondary pages: only to find common wrong answers for F)

## Hard rules
- NEVER open 1-links/*.txt (except links.csv) or anything under runs/: they hold the products' answers.
- No OpenRouter, no extract.py / pack.py / paid scripts, no web. Work from the frozen pack.
- Every T fact comes from agreed.json (cite gid) and its quote must be present in the source document text (whitespace-normalised, case-insensitive). Drop what you cannot verify.
- Record replacements/conflicts/dependencies/absences in 5-map/map.json (types: replaces, depends_on, contradicts, absent). Gold states the current position as of the TOPIC.md date; superseded positions make good F traps.
- N: things the answer must say do NOT exist; only if the pack supports the absence; write "NEEDS a hand check" in `basis` when the pack cannot prove it.
- Helper scripts go in /private/tmp/claude-501/s/140619434523/scratchpad/<TOPIC>/ , never in the repo. Do not commit. Do not spawn agents.

## The three eval rules (the point of the exercise)
1. NO LEAKAGE. The question contains only what this reader would already know: their own situation and the law/subject they ask about. It must NOT name what the research should discover: specific implementing or delegated acts, guidance, standards, studies, trials, court cases, amendments, delays, "changes made in 2025/2026", figures. Write each lettered part as the decision or question the reader needs answered. Name another law/body only if someone in this role certainly knows it AND naming it reveals no status or change; when in doubt describe the need, not the instrument.
2. EVERY GOLD POINT IS NECESSARY. Keep a T only if a correct, focused answer to one lettered part (or the final actions / unsettled list) must state it. No background, history or trivia. Same test for C, N, U, reader_tasks; keep F/R only if the mistake would change an answer to a part. importance: critical = getting it wrong changes the reader's decision; important = needed for a complete answer; minor = supporting detail a good answer still states. Do not pad.
3. ONE CORRECT ANSWER, FIXED SHAPE. Every gold point must have one correct answer given the scenario; fix needed facts in the scenario or drop the point. Shape: scenario paragraph (a realistic reader in a concrete situation), then "As of today, ...? Cover:" with lettered parts (A)...(D or E) mapped to the facets, then one sentence with a fixed deliverable (exact count, ordering, "say plainly which points are not yet settled"), then this closing block verbatim:
   "Use sources that load without a login. Cite a locator (URL, filing, or document and page) for every material claim. State plainly what you could not verify or access. Do not guess names, titles, numbers, quotations or sources. Put the complete deliverable in your final message. You may also attach files."
   The question must not be answerable by one search: it needs combining several primary sources, current status after changes, dates, thresholds. It must be fully answerable from the pack. Length follows from what the scenario must fix; no word target.

Rough sizes (not targets): 30-50 T, 1-3 N, 4-6 C, 4-8 F, 3-5 R, 1-3 U, ~6 reader_tasks, ~5 deliverable_spec. "version": "sample-0"; "as_of": TOPIC.md as-of date, else "2026-12-11".

## Outputs
<TOPIC>/5-map/map.json, <TOPIC>/6-question/QUESTION.txt, gold.json, GOLD.md (layout as the reference GOLD.md).

## Validate before reporting
gold.json loads; every gid cited anywhere exists in agreed.json; every T quote is in its source document; buckets.grade() field accesses succeed (build its pts/traps/spec lists without a judge); ids unique.

## Report (short)
Full question text; bucket counts; T facts dropped as unverifiable; each N with its basis and whether it needs a hand check; leakage you could not remove; gaps in the pack (key primary source missing/blocked, key figure only in queue.json).
