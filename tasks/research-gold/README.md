# Research benchmark: gold data, one folder per topic

Evidence first, question last. Each topic moves through the numbered folders in order.
Product runs that find the links live in runs/compare/2026-12-07-sources/; everything built from them lives here.

    <topic>/
      TOPIC.md               scope and facets
      1-links/               every link found: by the four products and the official-register searches   [script]
      2-sources/
        manual/              YOU: documents saved by hand, for pages that block scripts or need a login-free download
          INDEX.csv          one line per file you add: file, url, title, issuing body, document date, date saved, note
        fetched/             raw files the script downloads                                              [script]
      3-pack/
        evidence/            frozen primary sources as text, each with url, date, fingerprint, kind      [script]
        negative/            secondary pages, kept only to find common wrong answers                     [script]
      4-facts/               facts extracted by three model families, agreed facts, manual queue         [models + you]
      5-map/                 links between facts: replaces, contradicts, depends on, absent              [model + you]
      6-question/            the question, the gold buckets, reader tasks, deliverable spec              [you]
      7-checks/              difficulty baselines, hand-check sample, gold error rate                    [script + you]

## Adding a source by hand

1. Save the document into `2-sources/manual/` (PDF, saved web page, or copied text as .txt). Any file name.
2. Add one line to `2-sources/manual/INDEX.csv` with the address you got it from.
   A document without its address cannot be cited, so it will not be used.

Only primary sources become evidence: the law or rule itself, a court decision, a regulator's own page, a filing,
an official dataset, a drug label, a peer-reviewed paper. News and law-firm notes go in too if you like; they are
sorted into the negative pack automatically.

## Fact ids and the gold

`extract.py agree` numbers the facts all three model families agree on A0001… (`agreed.json`) and those two agree on
Q0001… (`queue.json`). A gold T fact cites one of these; its `agreement` field says `3of3` or `2of3`. A 2of3 fact is used
only after its quote was read in context in the source document. The question names its as-of date, and the gold states
the position on that date. Questions follow three rules: they name nothing the research should find, every gold point is
needed to answer a part, and each point has one correct answer given the scenario. `HAND-CHECKS.md` lists the "does not
exist" (N) points the frozen pack cannot prove.
