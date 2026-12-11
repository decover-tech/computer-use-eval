# Pass 2: close the gaps in one topic's gold

The topic already has a first-pass gold built under /private/tmp/claude-501/s/140619434523/scratchpad/GOLD_BRIEF.md (read it: every hard rule and the three eval rules still apply). Files: tasks/research-gold/<TOPIC>/6-question/{QUESTION.txt,gold.json,GOLD.md}, 5-map/map.json. First copy gold.json and QUESTION.txt to /private/tmp/claude-501/s/140619434523/scratchpad/<TOPIC>/pass1/ .

What changed since pass 1: facts that two of three model families agreed on (4-facts/queue.json) now have ids Q0001... (or Q001...). They MAY now become T facts, under these conditions:
- the quote is found verbatim in the source document (3-pack/evidence/<doc>.txt; whitespace-normalised, case-insensitive) AND you have read enough of the surrounding text to confirm the statement says what the source says (not a misreading, not a superseded draft, not a quoted proposal presented as law);
- it answers something the question asks (rule 2);
- give such a T item "agreement": "2of3"; give every agreed-fact T item "agreement": "3of3".

Do these, in order:
1. STALE OR WRONG POSITIONS. Find every point where the gold states an older position because the newer one was only in queue.json (e.g. an outlook later revised, a draft later finalised, a figure later restated). Replace it with the current position, cite the Q fact, move the old one to an F trap or map.json "replaces" where it is a plausible wrong answer. This is the most important step: the gold must never mark a correct current answer wrong.
2. UNSCORED ASKS. For every lettered part, every reader_task and every cell/column of the final deliverable: check the gold has at least one point that scores it. Where pass 1 left it unscored (its report listed "gaps": queue-only facts), add verified Q facts. If nothing in agreed or queue covers it, either reword the question so it no longer asks for it, or keep it and list it under "unscored" in your report; do not invent facts and do not add facts straight from evidence text that no model extracted (list those as "extraction missed: <doc> <what>" instead).
3. RULE-TEST LEAKAGE. Where the scenario states the conclusion of a legal or eligibility test (e.g. "more than twice the mean wage", "licensed by X board", "is an important entity"), replace it with the raw facts the reader would know, if the point stays determinate from those facts plus the pack. Otherwise keep it and say why.
4. Recheck N items: an N that a Q fact now contradicts must be fixed or removed.

Keep everything else as pass 1 unless one of the above requires a change. Do not grow T for its own sake.

Validate exactly as the brief says, treating Q ids as valid (they live in queue.json, same fields as agreed.json). Bump "version" to "sample-1" ("sample-2" for climate-disclosure). Regenerate GOLD.md (add an agreement column).

Report (short): what changed in steps 1-4 (each change one line, with ids), new bucket counts with how many T are 2of3, anything still unscored, every "extraction missed" item, and the final full question text only if it changed.
