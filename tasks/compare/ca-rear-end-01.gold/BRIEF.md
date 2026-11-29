# Gold research brief: ca-rear-end-01

## The prompt the products answered (law as of 29 November 2026)

I'm a plaintiff-side personal injury attorney in California. A new client comes in tomorrow: she was stopped in
traffic when another car hit her from behind, and her 9-year-old was in the back seat. Both were hurt. I don't know
yet whether her own car was insured, and I don't know who the other driver was. He may have been uninsured, driving
for Uber or Lyft, or a city employee in a city vehicle.

I need a thorough research memo before the meeting. For each of those possibilities, work out what it does to the
case: the deadlines I can't miss, who we can recover from and which insurance applies, how fault will be argued, and
what limits there are on the damages we can recover, including the medical bills. Check whether California law on
any of this has changed recently or is about to change, because I don't want to rely on something out of date.
Finish with what I should ask her and what I should have her bring.

## What you are building

A list of checkable legal points for ONE area of the answer key. Each point must be either right or wrong, and must
be backed by a passage you copied from a primary source that you actually opened in this session.

Grid rows (scenario): baseline (private insured at-fault driver) | client_uninsured (her own car had no insurance)
| um_uim (other driver uninsured or underinsured, incl. hit-and-run) | rideshare (other driver on Uber/Lyft)
| public_entity (city employee in a city vehicle) | child (the 9-year-old's separate claims) | all
Grid columns (question): deadlines | who_pays | fault | damages | changes | intake

## Rules

1. Primary sources only as evidence: California code text, court opinions, CACI jury instructions, Judicial Council
   forms/rules, DMV, Department of Insurance, CPUC, official bill text and bill history. Law-firm pages and news are
   leads only; never quote them as evidence.
2. leginfo.legislature.ca.gov often returns HTTP 403. If it does, use california.public.law (a copy of the code
   text) or codes.findlaw.com for the TEXT, and still record the official leginfo URL as `source_url` plus the URL
   you actually read as `read_url`. Opinions: courts.ca.gov, static.case.law, scholar/courtlistener, law.justia.com.
3. `evidence` must be copied character for character from the page you read (max about 120 words). No paraphrase.
4. If you cannot open a primary source that states the point, still record the point with "verified": false and say
   why in `verified_note`. Do not guess section numbers, amounts, dates or case names. Never mark verified from memory.
5. The law must be correct AS OF 29 November 2026. Check for amendments. For anything changed 2022-2027, record the
   bill, chapter and effective date. Record bills that died or are not yet in effect as points of kind "trap".
6. Be granular: one rule per point. Split the rule from its exceptions. Aim for depth: the common points and the
   ones only a careful researcher finds.
7. Harvest: read the two product answers (paths below), list every legal point they make in YOUR area, and verify
   each from a primary source yourself. A product's statement is never evidence. If a product's statement is wrong,
   record the correct point and put the product's version in `wrong_versions`.
8. Importance (provisional): "critical" = missing or misstating it could lose the claim or a large part of the
   recovery; "important" = a competent memo should have it; "minor" = good detail.

## Inputs

- Existing verified 27-point gold (reuse and re-verify what falls in your area): tasks/compare/ca-rear-end-01.yaml
- Product answers to harvest: runs/compare/ca-rear-end-01/chatgpt-app/r1/report.md and
  runs/compare/ca-rear-end-01/claude-cowork/r1/report.md
(all paths relative to /Users/raj/Decover_AI/Repos/computer-use-eval)

## Output (write these files; do not edit anything else in the repo)

1. tasks/compare/ca-rear-end-01.gold/parts/<area>.json  -- a JSON list of points:
   {"key": "short-unique-slug", "row": "...", "col": "...", "kind": "deadline|rule|exception|amount|procedure|change|trap|intake",
    "must": "what a correct answer must state, one sentence", "detail": "optional extra, or null",
    "importance": "critical|important|minor", "authority": "e.g. Code Civ. Proc. § 335.1",
    "evidence": "verbatim passage", "source_url": "official URL", "read_url": "URL actually read",
    "verified": true, "verified_note": "", "wrong_versions": ["common misstatement", ...],
    "effective": "date or null", "raised_by": ["chatgpt-app", "claude-cowork"] or []}
2. tasks/compare/ca-rear-end-01.gold/authorities/<slug>.txt -- for every authority you relied on: line 1 the URL
   read, line 2 the date read, then the full text of the section, or for an opinion the passages relied on with
   enough surrounding text to stand alone (at least the paragraph).
3. Your final message: counts (points, verified, unverified), the 5 points you are least sure of and why, and any
   place where the two products disagree with each other or with the law.
