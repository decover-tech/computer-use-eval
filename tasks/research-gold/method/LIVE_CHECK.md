# Live check of hand-check items

The frozen evidence pack cannot prove some gold items: mainly the "does not exist" (N) points, plus items the audit flagged. Your job is to check each assigned item against live, official sources on the web, and record the result.

Repo: /Users/raj/Decover_AI/Repos/computer-use-eval . The items are in tasks/research-gold/HAND-CHECKS.md: each line names a topic and an item id. The gold for each topic is in tasks/research-gold/<topic>/6-question/gold.json; read the item and its basis there. Use Python at ~/.cueval/venv/bin/python .

## Rules
- NEVER open <topic>/1-links/*.txt or anything under runs/. Those files hold the products' answers.
- Use WebSearch and WebFetch (or the web-fetch agent). Prefer primary or official sources: the regulator, court, legislature, agency, standards body or company filing. Use secondary sources only to find a primary one. Do not use paid services and do not log in. Do not send anything about this project, the user or Decover in a search or fetch: the queries are about the public subject only.
- The question is "as of" the gold's `as_of` date (7 or 8 Dec 2026). A document dated after as_of does NOT make the gold wrong, but record it as "changed after as_of" with its date.
- For each item, the verdict is one of:
  - CONFIRMED: the live source agrees with the gold as of as_of;
  - WRONG: a source dated on or before as_of contradicts the gold;
  - CHANGED-AFTER: the gold was right on as_of, but the position has since moved;
  - UNVERIFIABLE: you could not reach a decisive source.
  Give the URL, the source's date and a short verbatim quote.

## Fixing
Fix only WRONG items, and only by removing, narrowing or downgrading the item in gold.json, or by moving it to U. Never add a new fact that no model extracted (the T items must cite A or Q ids). Keep GOLD.md and map.json consistent. If the question must change, change QUESTION.txt and gold.json's question together.
- Before editing, back up the pre-check copies to /private/tmp/claude-501/s/140619434523/scratchpad/<topic>/live/.
- Bump "version" by one (sample-2 -> sample-3; sample-3 -> sample-4).
- Validate with: ~/.cueval/venv/bin/python tasks/research-gold/method/checkgold.py <topic> . Run it from tasks/research-gold. It must show no quote fails, no unknown gids, 0 dup ids, and grader ok.
- Do not commit. Do not spawn agents. Do not edit HAND-CHECKS.md (the lead updates it).

## Record
Write tasks/research-gold/<topic>/7-checks/LIVE-CHECK.md. It must contain:
- the date checked;
- the checker, stated as "model web check (Claude), not a human";
- one section per item: verdict, the source URL and date, the quote, and the fix (if any).

## Report (short)
One line per item: topic, item id, verdict, one-line reason, and any fix made.
