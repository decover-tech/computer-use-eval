# Live check: colorectal-screening

- Date checked: 2026-12-13 (gold as_of 2026-12-12)
- Checker: model web check (Claude), not a human
- Gold: unchanged, stays sample-2. Validation: `checkgold.py colorectal-screening` -> quote fails [], unknown gids [], dup ids 0, grader ok.

## N1: no new USPSTF colorectal draft or final recommendation since May 2021
**Verdict: CONFIRMED.**
- USPSTF recommendation page (live 2026-12-13): labelled "Final Recommendation Statement", release date "May 18, 2021"; no update notice. https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/colorectal-cancer-screening
- USPSTF "Recommendations in Progress" (live 2026-12-13, no page date): 14 topics developing a draft and 4 finalizing (e.g. cervical, perinatal depression, unhealthy alcohol use, vitamin D/falls); "Finalizing the Research Plan": "There are no topics at this stage now." Colorectal cancer is not listed at any stage. https://www.uspreventiveservicestaskforce.org/uspstf/recommendation-topics/recommendations-in-progress
- The only colorectal draft research plan on the site is dated "January 03, 2019" (the cycle behind the 2021 statement). https://www.uspreventiveservicestaskforce.org/uspstf/document/ResearchPlanDraft/colorectal-cancer-screening
- Fix: none. (Consistent with U3: a topic presentation is not a posted draft.)

## N2: no USPSTF recommendation covers blood-based tests
**Verdict: CONFIRMED.**
- Same 2021 final statement (current): "The USPSTF recommendation for screening for colorectal cancer does not include serum tests, urine tests, or capsule endoscopy for colorectal cancer screening because of the limited available evidence on these tests." It lists "serum- and urine-based colorectal cancer screening tests" as a research need. No newer statement exists (N1). https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/colorectal-cancer-screening
- Fix: none.

## Fairness fixes
None assigned for this topic.
