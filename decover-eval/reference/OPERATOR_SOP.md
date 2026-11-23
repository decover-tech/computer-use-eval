# Operator guide — running tasks on Perplexity Computer, Claude and Replit

You run the same tasks on other AI products the way a careful user would, and capture exactly what each product produced. You never help a product do better. This guide is all you need.

## 1. Before your first session

- Use only the dedicated eval accounts Leshani gives you. Never your own account; never share or rotate accounts.
- In each product: personal memory **off**, custom instructions **empty**, personal connectors **off** (sandbox connectors only when a task says so).
- Install a screen recorder that captures the whole app window with a visible clock (macOS: QuickTime "New Screen Recording", or the tool Leshani names).
- Pass the qualification: run the six practice packs (`operator qualify`) and get them accepted by Leshani.

## 2. Each run, step by step

1. Open the pack for this run (one folder per task × product). It holds `PROMPT.txt`, an `inputs/` folder, `RUN.yaml` (the cap in minutes, the scripted replies, what to capture) and an empty `capture/` folder.
2. Start a **new** chat or task in the product. Upload every file from `inputs/` (nothing else) before you submit. Upload time does not count.
3. Start the screen recording. Paste `PROMPT.txt` exactly as it is and submit. Write down the submit time from the clock (the import form asks for it).
4. While it runs, do nothing except:
   - If the product asks a question, answer **only** with the matching reply in `RUN.yaml`. If none matches, reply: "Use the assumptions stated in the task; otherwise state reasonable assumptions and proceed." Reply within 60 seconds.
   - Note the time of the first visible sign of work (a plan, a status line, a tool step) and the first visible answer text or file preview.
5. At the cap (or when it finishes, whichever is first):
   - Copy the final message completely into `capture/final_message.md` (use the product's copy button; do not edit).
   - Download every file it produced into `capture/files/` (use the product's own export; do not convert or fix files).
   - Capture **sources**: if sources appear only in a side panel or on hover, take screenshots that show every source and its link, and paste the links into `capture/sources.txt`.
   - Take a screenshot of the finished screen into `capture/screens/`.
   - If it is still running at the cap: capture what is visible, then press Stop. Note "stopped at cap".
6. Stop the recording; save it as `capture/recording.mp4`.
7. Fill the import form (`capture/import.yaml`): times (submit, first progress, first content, deliverable or stop), plan and mode shown, model shown (if any), app version, anything unusual (errors, crashes, rate limits, you had to log in again).
8. Run `cueval operator import <pack folder>` (or hand the folder to Leshani). Fix anything it reports missing.

## 3. Never

- Never suggest sources, rephrase the prompt, ask the product to improve or continue (unless `RUN.yaml` scripts it), fix or convert a file, or pick the better of two attempts.
- Never retry a run because the answer looked bad. Retry only for an evaluator fault (wrong file uploaded, recording failed) and write down why.
- Never bypass a CAPTCHA or bot check. If one appears, stop and tell Leshani.
- Never paste company, client or personal data into any product. Tasks contain only public or invented material.

## 4. UX scenarios (U1–U10)

Some packs are multi-turn scripts. Follow the script's turns in order, at the times it gives; record the whole session; answer the short rating questions at the end of the form only if you are the assigned rater for that pack.

## 5. Timing and scheduling

Leshani gives you task blocks: every product runs a block's tasks within 48 hours so live web content stays comparable. Several runs may go in parallel in separate windows if you can still capture each one properly.
