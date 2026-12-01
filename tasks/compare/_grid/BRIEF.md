# Brief: build one "grid" research task with a verifiable gold

You are building ONE evaluation task for AI research products (ChatGPT, Claude, Perplexity, Decover Computer).
Today is 1 December 2026. The products will be given a question and must research the open web. We grade their
report against a gold answer that YOU build from primary sources. Be exact: an error in the gold marks a correct
product wrong.

## The design (do not deviate)

The answer to the question must be a GRID: several entities x several attributes, where
1. every cell comes from a DIFFERENT primary document (one per entity at least), so no single article holds the grid;
2. several results must be CALCULATED from the cells (ratios, changes, rankings), so finding numbers is not enough;
3. the data is from a period published AFTER June 2026 where possible (models' training ends about then), and in
   any case the latest available period, so memory cannot answer it;
4. there are TRAPS: restated figures, differing definitions between entities, units, fiscal-year offsets, an
   outdated figure that ranks high in search, a commonly repeated wrong number. Find real ones; do not invent them;
5. a short conclusion follows from the numbers (who leads, who is deteriorating, what changed).

Size: 5 to 8 entities, 6 to 10 attributes, so 40 to 70 cells, plus 10 to 25 derived figures, 5 to 12 traps.

## The question

Write it the way a real professional would type it to a research assistant: the situation and what they need to
decide, in 80 to 160 words. It must NOT name a format, a length, a table, or the list of attributes verbatim as a
checklist; it should make clear which entities and which period, and what the comparison is for, so a good
researcher would naturally produce the grid. Do not mention that it is a test.

## Rules for the gold

- Primary sources only: the filing, registry record, label, statistical table or vendor document itself. Articles
  are leads only.
- Open every source in this session. Record the URL you actually read. Copy the passage or table row that shows
  each value as `evidence` (verbatim, short). Never fill a value from memory. If you cannot verify a cell, keep it
  with "verified": false and say why.
- Save the text (or the relevant table/section) of every source you rely on under `sources/<slug>.txt`: line 1 the
  URL, line 2 the date read, then the text. For large files save the relevant sections.
- Compute every derived figure with a script (`compute.py`, stdlib only) that reads `gold.json` cells and writes
  the derived values back, so they can be recomputed. Do not do arithmetic by hand.
- State units, period and currency for every cell. Give each numeric cell a `tolerance` (relative, e.g. 0.01, or
  absolute) that accepts normal rounding but rejects a wrong figure.
- Where a figure legitimately has two defensible values (GAAP vs adjusted, total vs segment), record both in
  `accepted` and say which is primary.
- Privacy: when a site asks automated clients for contact details (for example a User-Agent with an email), use a
  generic client name; never include any person's name or email.
- Edit nothing outside your task folder.

## Output: tasks/compare/<task_id>.grid/

1. `gold.json`:
{
 "id": "<task_id>", "domain": "...", "as_of": "2026-12-01", "prompt": "...",
 "why_no_single_source": "one or two sentences",
 "entities": [{"key": "...", "name": "..."}],
 "attributes": [{"key": "...", "name": "...", "definition": "exactly what counts", "unit": "..."}],
 "cells": [{"entity": "...", "attribute": "...", "value": 123.4, "unit": "...", "period": "...", "tolerance": 0.01,
            "accepted": [], "source_url": "...", "evidence": "verbatim", "source_file": "sources/x.txt",
            "verified": true, "note": ""}],
 "derived": [{"key": "...", "statement": "what a report should conclude, one sentence", "formula": "...",
              "inputs": ["entity.attribute", "..."], "value": 0.0, "unit": "...", "tolerance": 0.02,
              "importance": "critical|important|minor"}],
 "rankings": [{"key": "...", "statement": "...", "order": ["entity keys, best first"], "importance": "..."}],
 "changes": [{"key": "...", "statement": "what changed in the latest period and by how much", "evidence": "...",
              "source_url": "...", "importance": "..."}],
 "traps": [{"key": "...", "description": "...", "wrong": "what a careless report says", "right": "...",
            "evidence": "...", "source_url": "..."}],
 "conclusions": [{"key": "...", "statement": "a conclusion the numbers support", "depends_on": ["derived keys"],
                  "importance": "critical|important"}],
 "context_points": [{"key": "...", "statement": "a fact outside the grid a good report would add", "evidence": "...",
                     "source_url": "...", "importance": "important|minor"}]
}
2. `sources/` as described.  3. `compute.py`.
4. `README.md`: the task in plain words, how the gold was built, every cell you are unsure of, and what would make
   the task stale (for example a new quarterly filing) with the date that happens.

## Final message

Counts (cells, verified, derived, traps), the prompt, the five things you are least sure of, and whether any single
web page you found already contains most of the grid (if so, change the entities or attributes until none does,
and say what you changed).
