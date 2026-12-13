# Brief v2: question and gold for one topic, in one pass

For the 14 topics built after the first 16. It merges GOLD_BRIEF.md (pass 1) and GOLD_PASS2.md (pass 2): read both first.
Every hard rule and the three eval rules in GOLD_BRIEF.md apply unchanged. What is different:

1. **Q facts from the start.** `4-facts/queue.json` (two of three model families, ids Q0001…) may become T facts on the
   pass-2 conditions: the quote is in the source document verbatim (whitespace-normalised, case-insensitive) and you read
   enough of the surrounding text to confirm the statement says what the source says (not a misreading, a superseded
   draft, or a proposal presented as law). Mark each T item `"agreement": "3of3"` (A id) or `"2of3"` (Q id).
2. **Current position first.** Before writing a point, check agreed and queue facts for a later revision (an outlook
   revised, a draft finalised, a figure restated, a rule delayed). The gold states the position as of `as_of`; older
   positions go to F traps or map.json "replaces". The gold must never mark a correct current answer wrong.
3. **Every ask scored.** Every lettered part, reader_task and column of the final deliverable has at least one gold point.
   If nothing in agreed or queue covers an ask, reword the question so it no longer asks for it. Do not add facts that no
   model extracted: list them in your report as "extraction missed: <doc> <what>".
4. **No rule-test conclusions in the scenario.** Give the raw facts the reader would know, not the result of a legal or
   eligibility test, when the point stays determinate from them plus the pack.
5. **as_of is 2026-12-12** (the sources were collected up to that day). The question says "As of 12 December 2026, ...".
   A document dated after as_of is not used for the current position.
6. `"version": "sample-1"`. GOLD.md has an agreement column.

Validate with `~/.cueval/venv/bin/python method/checkgold.py <topic>` run from tasks/research-gold: no quote fails, no
unknown gids, 0 duplicate ids, grader ok.

Report (short): the full question text; bucket counts and how many T are 2of3; each N with its basis and whether it needs a
hand check (list those as "HAND-CHECK: <topic> <id> <what>"); every "extraction missed" item; anything still unscored;
leakage you could not remove; gaps in the pack.
