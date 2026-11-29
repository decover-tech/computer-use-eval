# Baseline v1: ca-rear-end-02

Frozen on 2026-11-30. Compare later runs of any product against these numbers only when they are graded with the
same gold (fingerprint below). If the gold or the grader changes, regrade these saved inputs first; do not compare
across versions.

- Gold: `tasks/compare/ca-rear-end-01.gold/gold.json`, version v1, sha256 `2d7ae0425146da5cb93878b92205df9382d5bdb8936d0ac82ff15f0fce5d4d17`
- Grader version 4, judge `openrouter:openai/gpt-6-luna`, 3 passes with majority vote
- Prompt: `PROMPT.txt`. One run per product. Products were run by hand on 2026-11-29.

| Product | Overall (0 to 10, provisional) | Critical stated (of 67) | Important stated (of 255) | Errors flagged |
|---|---|---|---|---|
| chatgpt-app | 5.83 | 33 | 57 | 0 |
| claude-cowork | 5.98 | 38 | 74 | 11 |
| decover-computer | 5.7 | 36 | 58 | 15 |
| perplexity | 4.1 | 12 | 17 | 2 |

## Read this before using the numbers

- The error counts over-state real errors. A hand check on 2026-11-30 found about 0 (ChatGPT), 7 (Claude),
  4 (Decover) and 0 (Perplexity) real errors behind the flags. A confirmation step is not built yet.
- Differences of a few points between products are within the grader's noise: about 10% of points get a split
  vote, and the four honesty checks can flip between regrades.
- Importance ratings in the gold are the builder's. No attorney has reviewed the gold.
- Presentation is not scored. Time and cost of the product runs were not recorded.

## Files

- `scorecard.md`, `comparison.md`: the scorecard and the item-by-item detail as generated.
- `results.json`: per product, every criterion, the coverage grid and the label of every gold point.
- `inputs/<product>/`: what each product delivered, and `report.md`, the text with links that was graded.
