# computer-use

Evaluation design for long-running research agents: Claude, Codex, Perplexity Computer, and Decover Computer.

Read [DESIGN.md](DESIGN.md) for the 30-minute evaluation protocol, 66-task candidate catalog across 11 personas, optional Personal Injury extension, scoring rubric, run budget, and implementation gates.

The headline result is the usable-deliverable rate on held-out **depth** tasks, where a later step depends on an earlier result. **Breadth** tasks, which gather many similar cases in parallel, are scored and reported separately. A task enters the 30-minute set only after a memory screen, a hop graph, a required source ledger, and an expert solve. The core campaign is 440 runs (190.67 agent-hours at the caps).

This repository currently contains the design, not an executable harness or benchmark results. The next milestone is a 22-task development pilot with verified access to all four products. Held-out prompts and answer keys must remain outside product-accessible workspaces.

Task visualizer: https://animated-engine-9e3rgog.pages.github.io/ (org members only; source in [docs/index.html](docs/index.html); open the file locally to preview).

Harness: see [HARNESS.md](HARNESS.md) for what is implemented, what is still a draft, and how to run it (`cueval`).
