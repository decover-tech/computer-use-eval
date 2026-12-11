# Independent audit of one topic's gold

You did not build this gold. Your only job is to find errors in it, then fix the confirmed ones. Assume errors exist: earlier passes found facts stated as "pending" that a later order had decided, draft law stated as settled, and a scenario wording that did not fix a single answer.

Repo: /Users/raj/Decover_AI/Repos/computer-use-eval . Topic: tasks/research-gold/<TOPIC>/ . Python: ~/.cueval/venv/bin/python .
Gold: 6-question/QUESTION.txt, gold.json, GOLD.md; 5-map/map.json. The grader that reads gold.json is harness/compare/buckets.py.
Rules the gold must meet: /private/tmp/claude-501/s/140619434523/scratchpad/GOLD_BRIEF.md (read it) and GOLD_PASS2.md (same folder).

## Hard rules
- NEVER open 1-links/*.txt (except links.csv) or anything under runs/: they hold the products' answers.
- No OpenRouter, no paid scripts, no web. Work from the frozen pack: 3-pack/evidence/, 3-pack/index.csv, 3-pack/negative/ (secondary, only for traps), 4-facts/agreed.json (A ids), queue.json (Q ids), single.json (leads only).
- Do not commit. Do not spawn agents. Helper scripts go in /private/tmp/claude-501/s/140619434523/scratchpad/<TOPIC>/audit/ . First copy gold.json, QUESTION.txt and map.json there as pre-audit backups.

## Check every item, not a sample
For each T, N, C, F, R, U item, reader_task and deliverable_spec line:
1. CURRENT AS OF the gold's as_of date: search the evidence (grep 3-pack/evidence for the key names, numbers, docket/regulation ids) for any LATER document that changes, decides, delays, withdraws, corrects or restates it. Document dates are in each file's header. A fact all three models agreed on can still be stale.
2. SUPPORTED: the quote is in its source and the source actually says the statement (read the surrounding text: not a proposal, draft, comment letter, someone else's view, a different jurisdiction/product/population, or a misread table).
3. RIGHT FOR THIS SCENARIO: given the scenario facts, the point has exactly one correct answer and the gold's answer is it. Check thresholds, dates, entity types and arithmetic yourself.
4. FAIR TO A CORRECT ANSWER: an F trap or R pattern must not penalise a statement that is also true (e.g. true under the law in force today though a change is pending; a different but valid measurement basis). A C conclusion must follow from its premises. A U must really be unsettled in the pack, an N's absence really supported.
5. QUESTION: no leakage (names what the research should find, or states the conclusion of a legal/eligibility test), every part is scored, nothing scored that is not asked.

## Fix
Fix each CONFIRMED error in gold.json (and QUESTION.txt / map.json / GOLD.md to match): correct, replace, downgrade, or remove the item. Use only A or Q facts as T (Q only after reading it in context; set "agreement"). Do not add facts no model extracted; list them instead. If unsure whether something is an error, do not change it: list it as "doubtful" with your reasoning. Keep ids stable where you can; if you renumber, say so.

Validate after fixing: ~/.cueval/venv/bin/python /private/tmp/claude-501/s/140619434523/scratchpad/checkgold.py <TOPIC> must show no quote fails, no unknown gids, 0 dup ids, grader ok. Bump "version" (sample-1 -> sample-2; sample-2 -> sample-3).

## Write the audit record
tasks/research-gold/<TOPIC>/7-checks/AUDIT.md: date, auditor = "independent model audit (Claude), not a human", items checked per bucket, each confirmed error (id, what was wrong, evidence doc + date, fix), each doubtful item, extraction misses, and the error rate (confirmed errors / items checked).

## Report (short)
Counts checked, confirmed errors with one line each, doubtful items, whether the question changed (if so, the changed sentences only).
