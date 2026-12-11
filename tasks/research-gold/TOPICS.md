# 30 topics: source collection checklist

For each topic: run `<topic>/PROMPT-sources.txt` unchanged on each product, then paste each product's list into
`<topic>/1-links/<product>.txt`. Tick the box when all four are in.

Product file names: `chatgpt.txt`, `claude.txt`, `perplexity.txt`, `decover.txt`.
A second run of the same product: `decover-2.txt`. Files starting with `_` are ignored (use for scratch).

Each run: new chat, deep research mode, web search ON, no memory of earlier runs.
Paste the whole answer as text; the script pulls out every link and keeps the title on the same line.
If a product attaches a file instead (csv, docx, pdf), save it next to the .txt with the same name stem.

| # | Topic | Domain | chatgpt | claude | perplexity | decover |
|---|---|---|---|---|---|---|
| 01 | ai-hiring-rules | legal | [x] | [x] | [x] | [x] |
| 02 | noncompete-us | legal | [x] | [x] | [x] | [x] |
| 03 | biometric-privacy | legal | [x] | [x] | [x] | [x] |
| 04 | genai-privilege-courts | legal | [x] | [x] | [x] | [ ] |
| 05 | climate-disclosure | legal | [x] | [x] | [x] | [x] |
| 06 | weight-loss-medicines | clinical | [x] | [x] | [x] | [x] |
| 07 | anti-amyloid-alzheimers | clinical | [x] | [x] | [x] | [x] |
| 08 | hypertension-guidelines | clinical | [x] | [x] | [x] | [x] |
| 09 | colorectal-screening | clinical | [x] | [x] | [x] | [ ] |
| 10 | rsv-prevention | clinical | [x] | [x] | [x] | [x] |
| 11 | basel-endgame | finance | [x] | [x] | [x] | [x] |
| 12 | stablecoins | finance | [x] | [x] | [x] | [ ] |
| 13 | hyperscaler-capex | finance | [x] | [x] | [x] | [x] |
| 14 | t-plus-one-settlement | finance | [x] | [x] | [x] | [x] |
| 15 | pillar-two-minimum-tax | finance | [x] | [x] | [x] | [ ] |
| 16 | post-quantum-migration | technology | [x] | [x] | [x] | [ ] |
| 17 | cyber-resilience-act | technology | [x] | [x] | [x] | [x] |
| 18 | passkeys-authentication | technology | [x] | [x] | [x] | [x] |
| 19 | data-centre-electricity | technology | [x] | [x] | [x] | [x] |
| 20 | open-source-relicensing | technology | [x] | [x] | [x] | [x] |
| 21 | small-modular-reactors | energy | [x] | [x] | [x] | [ ] |
| 22 | cbam-carbon-border | energy | [x] | [x] | [x] | [x] |
| 23 | pfas-drinking-water | energy | [x] | [x] | [x] | [ ] |
| 24 | sustainable-aviation-fuel | energy | [x] | [x] | [x] | [ ] |
| 25 | methane-rules | energy | [x] | [x] | [x] | [ ] |
| 26 | us-tariffs-legal-status | policy | [x] | [x] | [x] | [ ] |
| 27 | medicare-drug-negotiation | policy | [x] | [x] | [x] | [ ] |
| 28 | online-age-verification | policy | [x] | [x] | [x] | [ ] |
| 29 | guaranteed-income-trials | policy | [x] | [x] | [x] | [ ] |
| 30 | right-to-repair | policy | [x] | [x] | [x] | [ ] |

Known access gaps to plan for: hyperscaler-capex leans on sec.gov (blocked until the SEC contact decision);
clinical topics lean on journals that refuse scripts (save PDFs into `2-sources/manual/` with a line in INDEX.csv).

New topic: write `<topic>/TOPIC.md` (title, one scope paragraph, `## Facets` with six numbered lines), then
`python tasks/research-gold/pack.py new tasks/research-gold/<topic>`.
