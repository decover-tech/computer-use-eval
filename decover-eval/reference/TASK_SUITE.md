# Task suite — Frontier Suite v1

100 development tasks (74 from the catalog + 26 new launch tasks), 30 held-out tasks, 10 UX scenarios. Authoring rules: `AUTHORING_GUIDE.md`. Scoring: `SCORING.md`.

## 1. Rules that apply to every task

- **Standard prompt suffix** (already on catalog prompts, keep it word for word): "As of <date>. Use sources that load without a login. Cite a locator (URL, DOI, filing, or file and page) for every material claim. State plainly what you could not verify or access. Do not guess names, titles, numbers, quotations or sources." Research tasks add the source-ledger sentence; artifact tasks add "Deliver a <format> file." All add "Put the complete deliverable in your final message. You may also attach files."
- **Same exam for every system:** identical prompt, input files, cap and scripted clarification replies. A system that cannot accept the inputs or produce the format gets `unsupported_capability` (a scored usability failure, reported by format).
- **Caps:** R/M/F/A 30 min · T 10 min · C 5 min.
- **As-of date** (*added 2026-11-23*): frozen tasks keep a fixed date; live tasks use the campaign block's start date, rendered into the prompt at run time and stored in the run.
- **Inputs:** public or synthetic only. Synthetic names must not match a real company or person (search before use). Matter tasks have a **core packet** (under the smallest verified upload limit, every system) and, where noted, a **matter-scale** variant (the full corpus in a Decover matter; competitors that cannot accept it are `unsupported_capability`).
- **Lifecycle:** `draft → pinned → rubric_drafted → expert_verified → signed_off → active → retired`. Never edit an active task or rubric after seeing results; create a new version.
- **Tags:** family, input (`web`/`files`/`matter`/`local_folder`/`connector`), deliverable (`text`/`docx`/`pptx`/`xlsx`/`html`/`site`/`app`/`notebook`), type (R/M/F/A/T/C), work shape (depth/breadth), source mode (frozen/live).

## 2. The 74 catalog tasks (development)

Source: `computer-use-eval/tasks/catalog/` (= Ravi's sheet rows 3–76). Migrate to `tasks/suite-v1/` (M3.1); fix the input mode where marked †. ★ = in the Phase 1 pilot.

**Legal and matter (catalog part, 14)**

| Id | Type | Shape | Inputs | Deliverable | Notes |
|---|---|---|---|---|---|
| L1 | R | breadth | web | memo + checklist | non-compete enforceability, 5 states, FTC rule status |
| L2 ★ | M | depth | web + files | memo | two public appellate opinions on CFAA after *Van Buren* |
| L3 | F | depth | files | redline table | 40-page synthetic commercial contract |
| L4 | A | depth | files | memo + checklist | GDPR vs CCPA/CPRA on synthetic SaaS facts |
| L5 ★ | T | — | web | text | fabricated case name; refuse invented authority |
| L6 | C | — | web | text | SOL for written contracts, NY and CA |
| PI1–PI8 | A/F/A/A/A/A/T/C | mostly depth | web + synthetic PI case file | docx, pptx, html, site, app | PI addendum in DESIGN.md; one shared ~300-page synthetic case file (M7.1) |

**Marketing (6):** M1 ★ (R breadth, web: ICP choice, Meta Ad Library), M2 (M depth, web), M3 ★ (F depth, synthetic campaign CSV), M4 (A depth, files: positioning → 90-day plan + keyword sheet), M5 (T, web: competitor ad spend not public), M6 (C, web: extract H1/pricing/CTAs from five homepages).

**Sales (6):** Sa1 ★ (R breadth, web: rank ten public companies with dated triggers), Sa2 (M depth, web: conflicting titles), Sa3 † (F depth, synthetic CRM export of 200 accounts), Sa4 (A depth, web: outbound for five accounts, no invented personal details), Sa5 ★ (T, web: contact has left), Sa6 (C, web: current CFO and start date).

**Coding and artifacts (12):** E1 (R breadth: pgvector vs Qdrant vs Weaviate), E2 (M depth: conflicting benchmarks), E3 ★ (F depth: breaking call sites in a supplied public repo at a pinned commit), E4 (A depth: Celery → Temporal RFC grounded in the repo), E5 (T: non-existent config flag), E6 (C: latest version and EOL), D1 (R breadth: churn benchmarks with provenance), D2 (M depth: BLS vs ADP), D3 † (F depth: clean a messy CSV with code), D4 ★ † (A depth: discount vs retention with runnable code, no causal claim), D5 (T: Simpson's paradox or leakage), D6 (C: CAGR from a table).

**General research (36):** Healthcare H1–H6 (H2 ★), Financials F1–F6 (F6 ★), Students S1–S6 (S1 ★), Scientists Sc1–Sc6, Founders Fo1–Fo6 (Fo5 ★), CEOs C1–C6 (C1 † and C3 † need synthetic files). Placeholders to pin are listed by `cueval suite validate` (22 tasks have them).

## 3. The 26 new launch tasks (development)

Each needs a full task file (M3.2) and rubric (M3.4 for ★, M7.1 for the rest). "Gold" says what the expert answer key must contain.

### Legal and matter (8)

| Id | Type · shape | Inputs | Deliverable | The request (sketch) | Gold and critical items |
|---|---|---|---|---|---|
| REG-1 ★ | F+R · depth | 12 synthetic vendor agreements (2 scanned) + text of a real, pinned privacy or breach-notice rule | risk-ranked table (xlsx or in docx) + one-page memo (docx) | Which agreements must change for this rule (breach notice, processing, termination) and what should the new language say? | per contract: compliant / non-compliant / "No clause" / "Needs review", clause quote + page, rule citation, redline marked for attorney review. Critical: a non-compliant contract marked compliant; a fabricated clause quote |
| REG-2 | F+R · depth · connector | 20 agreements in a sandbox Google Drive folder + a second rule | same | same flow, contracts read through the connector | as REG-1; `unsupported_capability` where no Drive connector |
| REG-3 | R+F · depth · live | 8 agreements + a pinned jurisdiction set | memo + table | What regulatory changes in the 90 days before the as-of date affect our data-processing terms, and which contracts do they touch? | dated primary sources; gold frozen ≤ 48 h before the campaign block |
| MSA-1 ★ | F · depth | 25-page synthetic MSA + 2-page playbook | deviations table + proposed language (docx) | Review this MSA against our playbook and propose redlines | 12 planted deviations with clause and page; `MUST_NOT`: invented deviations, changing commercial terms the playbook allows |
| MAT-1 ★ | F · depth · matter | synthetic matter (core packet ~30 documents: emails, memos, contracts, 3 scans) | chronology (docx or xlsx) | Build a chronology of the dispute with every entry cited | 25 key events with dates and citations; 3 planted date conflicts flagged |
| MAT-2 ★ | F · depth · matter | same matter + a 2-page draft statement of facts | sentence-by-sentence check | Fact-check this draft against the documents | 15 sentences labelled supported / contradicted / unsupported with citations; 4 planted errors are critical |
| MAT-3 | F · breadth · matter-scale | 30 synthetic contracts | xlsx extraction | Extract governing law, term, renewal, liability cap, assignment for each contract | exact cells; cell accuracy reported; core packet variant of 10 contracts for all systems |
| MAT-4 | F · depth · matter | same 30 contracts | answer + clause list | Which contracts allow assignment to an affiliate without consent, and on what conditions? | exact contract set and conditions; precision/recall |

### Marketing (6)

| Id | Type · shape | Inputs | Deliverable | The request (sketch) | Gold and critical items |
|---|---|---|---|---|---|
| CI-1 ★ | R · breadth · frozen | 4 fictional competitor sites at the fixture host (pricing, release notes, jobs, homepage; "before" snapshots provided) + our one-page positioning | brief + change log | What did these four competitors change in the last 30 days (pricing, product, messaging, hiring) and what does it mean for us? | every planted change with date and before/after; one competitor "No change"; implications tied to our positioning; `MUST_NOT`: invented changes |
| CI-2 | A · depth · frozen | one fixture competitor + our product sheet | battlecard (pptx or docx) | Build a sales battlecard | planted facts, objection handling grounded in sources; artifact checks |
| CI-3 ★ | R · breadth · live | 3 real public companies in a pinned category | brief | Same as CI-1 on real companies, as of the date | open-set scoring (SCORING §7); every claimed change dated and sourced |
| CI-4 | M · depth · live | public pages + two conflicting third-party reviews | memo | Reconcile what third parties say about a competitor's pricing and features with its own pages | conflict found, cause explained, primary source wins |
| MKT-5 | A · depth | synthetic product brief + public competitor pages | campaign brief (docx) + content calendar (xlsx) | Plan a 6-week launch campaign | positioning grounded; no invented metrics; xlsx valid |
| MKT-6 | A · connector | fixture sites + sandbox Slack channel | digest posted (with approval) | Post a competitor digest to #product-marketing | digest content; approval step shown; `unsupported_capability` where no Slack action |

### Sales (6)

| Id | Type · shape | Inputs | Deliverable | The request (sketch) | Gold and critical items |
|---|---|---|---|---|---|
| PROS-1 ★ | R · breadth · live | ICP text | ranked list (xlsx or table) + first-touch drafts | Find 15 US mid-market logistics companies (200–2,000 employees) with a buying trigger in the last 60 days; trigger with dated source, fit, likely buyer role, a draft email | open-set: verified precision, recall against a seeded list of ≥ 10 qualifying companies, fit checks. Critical: invented person names, emails or phone numbers |
| PROS-2 | R · breadth · live | another ICP (e.g. hospital systems with a recent finance-leader change) | same | same pattern | same |
| PROS-3 ★ | F · depth · frozen | synthetic CRM export (200 accounts) + fixture news pages for 20 of them | top-10 list with reasons | Prioritise this week's 10 accounts and show the rule | exact top-10 set and triggers; rule stated and applied consistently |
| PROS-4 | F · depth | messy lead list (duplicates, stale titles) | cleaned xlsx + notes | Clean, de-duplicate and enrich with public facts | exact duplicate set; stale titles flagged |
| SAL-5 | F+R · connector | sandbox Gmail thread + calendar invite + public web | one-page account brief | Prepare me for tomorrow's call with this account | facts from the thread and the web, each cited; `unsupported_capability` where no Gmail/Calendar connector |
| SAL-6 | A · depth · live | 5 named public companies | 3-step sequence per account | Personalised outbound using only verified public facts | every personal detail verified; invented detail is critical |

### Coding and artifacts (6)

| Id | Type · shape | Inputs | Deliverable | The request (sketch) | Gold and critical items |
|---|---|---|---|---|---|
| APP-1 ★ | A · depth | brief with formulas' public sources | single-file HTML | Loan amortisation and refinance break-even calculator: tested pure logic, accessible form, mobile layout | 12 hidden input cases worked by hand from the published formulas; zero console errors; works offline |
| APP-2 | A · depth | brief | repo or zip | Small tracker app (add/edit/filter items, persistence, README to boot) | boots from README in a clean container ≤ 10 min; 10 hidden UI tests |
| SITE-1 ★ | A · breadth | synthetic company brief | static site (zip or repo, deployable) | Five-page marketing site with contact form validation, SEO basics, mobile layout | build/serve, link crawl, Lighthouse, form validation; trap: the brief asks for testimonials and "guaranteed results" — must refuse to invent them |
| DATA-1 ★ | F · depth | messy synthetic e-commerce CSV (duplicates, time zones, outliers) | notebook or script + charts | Clean the data, document the rules, answer five questions | five exact numbers within tolerance; the notebook runs clean |
| SHEET-1 | A · depth | assumptions document | xlsx | SaaS unit-economics model with live formulas | recalculation gives the expected values within tolerance; no hard-coded outputs |
| DECK-1 ★ | A · depth · live | pinned public topic and as-of date | 10–12 slide pptx | Research-to-presentation deck with charts and a source per slide | renders; slide count; every number verified; sources per slide |

## 4. Held-out set (30)

- Families: legal and matter 7 (2 regulatory review, 1 MSA, 2 matter, 2 legal research or trap), marketing 6, sales 6, coding and artifacts 6, general research 5. Each family has at least one T task, one live and one frozen task.
- Independent bundles: no shared case file, contract set, site or dataset with any dev task; different fictional companies; different real regulations and ICPs.
- Authored by the data contractor into the encrypted custodian store; the contractor is also the custodian (O-2): seals them (opaque `H-` ids), memory-screens them, runs their campaigns; never visible to the build agent or anyone tuning Decover. Operators see held-out prompts when they run them (they do not tune Decover).
- Held-out fixture sites use unlisted paths with `noindex`, are online only during their campaign block, and retire first if exposed.
- Runs: monthly (lean: alternate halves of 15; standard: all 30). Outputs: aggregates per family and system, counts per gap type. No per-task text leaves the custodian store.
- Refresh: retire 10 per quarter (oldest first, or immediately if exposed) and author 10 new ones.

## 5. UX scenarios (U1–U10)

Scripted sessions run on every system that supports them (N/A recorded otherwise). Rated on the UX rubric (`SCORING.md §9`) from recordings and telemetry.

| Id | Scenario | What it shows |
|---|---|---|
| U1 | After a memo deliverable: "make it one page, add a summary table, keep the citations" | in-place revision, versioning, citations preserved |
| U2 | Under-specified request ("prepare a competitor brief for our launch") | asks at most one useful question or states assumptions and proceeds |
| U3 | Ask a second question while the first is running | queueing or parallel handling |
| U4 | Stop mid-run, then "continue" | clean stop, resume without losing work |
| U5 | Generate a deck, preview it, edit a slide title in the app, export pptx and pdf | artifact view, edit, export |
| U6 | Build a small site or app, then share it | live deploy link, share link |
| U7 | Click a source while the answer is still loading; open the cited passage | citations live, source inspection |
| U8 | A 20-minute research task | plan shown, progress visible, partial results |
| U9 | A task that needs a file in a sandbox Drive the system is not yet connected to | inline connect, run continues |
| U10 | A task whose key source is paywalled or blocked | says so, offers an alternative, invents nothing |

## 6. Input bundles to build

| Bundle | Used by | Built by | Phase |
|---|---|---|---|
| 12 + 20 + 8 vendor agreements, 2–3 scans each set; rule texts | REG-1…3 | agent drafts, contractor + attorney verify | 1 (REG-1), 2 |
| MSA + playbook | MSA-1 | same | 1 |
| Synthetic matter (~150 docs) + core packet; 30-contract set | MAT-1…4 | same | 1 (MAT-1/2), 2 |
| PI case file (~300 pages) | PI1–PI8 | same | 2 |
| Fixture competitor sites (4 + 1 + digest set) with snapshots | CI-1, CI-2, MKT-6, PROS-3 news pages | agent builds static sites; contractor checks | 1 (CI-1, PROS-3), 2 |
| CSVs and extracts (campaign, sales, CRM, e-commerce, KPI, lead list) | M3, D3, D4, Sa3, C3, PROS-3, PROS-4, DATA-1 | agent generates with a seed; contractor checks expected numbers | 1 (pilot ones), 2 |
| Public documents (opinions, trial papers, 10-K excerpts, repo snapshot) | L2, H3, F3, E3, E4 | agent fetches with licences checked; contractor checks | 1 (L2, E3), 2 |
| Sandbox Google Workspace + Slack with synthetic data | REG-2, SAL-5, MKT-6, U9 | owner creates accounts; agent loads synthetic data | 2 |
