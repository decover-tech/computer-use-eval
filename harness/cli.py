"""cueval: command line for the long-horizon research agent eval."""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import yaml

from . import admission, catalog, splits
from .adapters.browser import BrowserAdapter, login as browser_login
from .adapters.codex import CodexAdapter
from .adapters.decover_api import DecoverApiAdapter
from .adapters.decover_chat import DecoverChatAdapter
from .adapters.perplexity_mcp import PerplexityComputerMcpAdapter
from .adapters.replit_mcp import ReplitMcpAdapter
from .adapters.api_reference import ClaudeApiAdapter, OpenAIResponsesAdapter, OpenRouterResearchAdapter
from .adapters.mock import MockAdapter
from .adapters.operator import load_capture, operator_sheet
from .analysis import report as rpt
from .analysis import scoreboard as sb
from .analysis.aggregate import load_rows
from .budget import core_budget
from .extract import extract_text, normalized_view
from .home import describe as describe_home, home
from .meter import BudgetExceeded
from .judges.panel import judge_run, load_panel
from .models import RunRecord, load_system
from .pins import is_v2
from .runner import find_rubric, finalize, load_tasks, run_live
from .scoring import expectation_failures, score_run
from .util import parse_iso, slug
from .validators.artifacts import validate_bundle

ADAPTERS = {"codex": CodexAdapter, "browser": BrowserAdapter, "mock": MockAdapter, "decover_api": DecoverApiAdapter,
            "decover_chat": DecoverChatAdapter, "replit_mcp": ReplitMcpAdapter, "perplexity_mcp": PerplexityComputerMcpAdapter,
            "claude_api": ClaudeApiAdapter, "openrouter_research": OpenRouterResearchAdapter,
            "openai_responses": OpenAIResponsesAdapter}


def paths(a):
    root = Path(a.root)
    cust = Path(a.custodian_dir) if getattr(a, "custodian_dir", None) else None
    task_dirs = [root / "tasks/catalog", root / "tasks/dev", root / "tasks/decover"] + ([cust / "holdout"] if cust else [])
    return root, cust, task_dirs


def cmd_paths(a):
    """Where the code runs from and where every kind of eval data lives."""
    print(f"{'code':<14} {Path(__file__).resolve().parent}")
    print(f"{'legacy --root':<14} {Path(a.root).resolve()}")
    for name, path, state in describe_home(home()):
        print(f"{name:<14} {path}  [{state}]")


def cmd_contracts(a):
    """Schemas, layout, ignore rules, staged files and the legacy golden check (quality gate)."""
    from .contracts_check import run_all
    return 0 if run_all(a.only.split(",") if a.only else None) else 1


def cmd_custodian(a):
    """Held-out custody: custodian role only (CUEVAL_ROLE=custodian); prints counts, never task text."""
    import getpass as _getpass
    from .custodian import store as cust
    h = home()
    try:
        cust.require_role()  # before any prompt: never ask a non-custodian for a secret
        needed = {"keygen": "out", "init": "recipient", "seal": "src", "verify": "identity"}.get(a.action)
        if needed and not getattr(a, needed):
            raise cust.CustodianRefused(f"`custodian {a.action}` needs --{needed}")
        if a.action == "keygen":
            phrase = _getpass.getpass("New passphrase for the identity: ")
            if phrase != _getpass.getpass("Repeat it: "):
                raise cust.CustodianRefused("the passphrases differ")
            print(f"identity written to {a.out} (keep it off this machine when not in use); recipient: "
                  f"{cust.keygen(Path(a.out), phrase)}")
        elif a.action == "init":
            print(f"store created: {cust.init(h, a.recipient)}")
        elif a.action == "seal":
            counts = cust.seal(h, Path(a.src))
            print(f"sealed {sum(counts.values())} tasks: {dict(counts)}. Delete the plaintext in {a.src} once `verify` passes.")
        elif a.action == "verify":
            identity = cust.load_identity(Path(a.identity), _getpass.getpass("Passphrase: "))
            opened = cust.open_all(h, identity)
            intact, n, head = cust.verify_log(cust.require_store(h))
            print(f"{len(opened)} tasks decrypt and match their seal; access log {'intact' if intact else 'BROKEN'} ({n} entries)")
            print(f"log head {head}: note it outside the store; next time it must be the same head or a later one "
                  "(a cut tail or a rewritten log shows only that way)")
            return 0 if intact else 1
        elif a.action == "counts":
            print(dict(cust.counts(h)))
    except cust.CustodianRefused as e:
        print(f"refused: {e}")
        return 2


def cmd_mcp(a):
    """A person signs in once to a system's MCP server (OAuth + PKCE in their browser); tokens stay in ~/.cueval/auth."""
    from .mcp_oauth import McpAuth
    from .targets import AuthError
    root, _, _ = paths(a)
    s = get_system(root, a.system)
    if s.surface_kind != "mcp" or not s.adapter_args.get("server_url"):
        sys.exit(f"{s.id} is not an MCP system")
    auth = McpAuth(s.id, s.adapter_args["server_url"], client_id=s.adapter_args.get("oauth_client_id"))
    try:
        granted = auth.login(lambda url: print(f"Open this URL in a browser signed in as the eval account:\n{url}", flush=True))
    except AuthError as e:
        print(f"sign-in failed: {e}")
        return 1
    print(f"signed in to {granted['server']} via {granted['issuer']} (scope {granted['scope'] or 'default'}); "
          f"tokens in {auth.store.path} (mode 600)")


def cmd_decover(a):
    """Device login to a remote Decover target: a person approves the code in the browser."""
    from .targets import AuthError, RemoteAuth, get_target
    try:
        cfg = get_target(a.target)
        if cfg.auth != "device_login":
            print(f"{a.target} uses the local dev identity: nothing to sign in")
            return 0
        auth = RemoteAuth(a.target, cfg)
        who = auth.login(lambda code, url: print(f"Open {url} in a browser signed in as the eval account and approve "
                                                 f"code {code}. Waiting up to 10 minutes.", flush=True))
        print(f"signed in to {a.target} as {who.get('email')} (org {who.get('org_id')}); tokens in {auth.store.path} (mode 600)")
    except AuthError as e:
        print(f"sign-in failed: {e}")
        return 1


def cmd_targets(a):
    """Read-only facts about a target: who the eval is signed in as, skills version, Computer capabilities."""
    from .adapters.decover_api import Session
    from .targets import WEB_FEATURES, AuthError, RemoteAuth, check, get_target
    try:
        cfg = get_target(a.target)
        if cfg.auth == "dev_identity":
            s = Session(cfg.origin)
            s.sign_in()
            skills = s.call("GET", f"{s.origin}/master/api/v1/skills")
            boot = s.call("GET", "/bootstrap?protocol=1&features=" + ",".join(WEB_FEATURES))
            facts = {"target": a.target, "origin": cfg.origin, "account": "dev identity (local only)",
                     "skills_version": skills.get("version"), "skills_offered": len(skills.get("skills", [])),
                     "computer_capabilities": boot.get("capabilities"), "computer_skills": boot.get("skills")}
        else:
            facts = check(a.target, RemoteAuth(a.target, cfg))
        print(json.dumps(facts, indent=1, default=str))
    except (AuthError, RuntimeError, OSError) as e:
        print(f"check failed: {e}")
        return 1


def cmd_operator(a):
    """Operator v2: packs for apps a person runs, their import, and the six qualification packs."""
    import yaml as _yaml
    from . import operator_pack as op
    root, cust, dirs = paths(a)
    out_base = home().data / "operator"
    try:
        if a.action == "qualify":
            system = get_system(root, a.system)
            packs = op.make_qualification(system, out_base / "qualify" / system.id)
            print(f"{len(packs)} practice packs -> {packs[0].parent}")
        elif a.action == "pack":
            tasks = load_tasks(dirs + [root / "tasks/suite-v1"])
            task, system = tasks[a.task], get_system(root, a.system)
            tier = a.tier or task.run.eligible_tiers[-1]
            pack = op.make_pack(task, system, out_base / (a.campaign or "adhoc"), tasks_dir=root / "tasks", tier=tier,
                                repeat=a.repeat, campaign_id=a.campaign)
            print(f"operator pack -> {pack}")
        elif a.action == "import":
            pack = Path(a.pack)
            run = _yaml.safe_load((pack / "RUN.yaml").read_text())
            practice = {t.id: t for t in op.practice_tasks()}
            task = practice.get(run["task_id"]) or load_tasks(dirs + [root / "tasks/suite-v1"])[run["task_id"]]
            system = get_system(root, run["system_id"])
            raw = op.import_pack(pack, task, system)
            rec = finalize(task, system, run["tier"], int(run.get("repeat", 1)), raw, home().data / "runs")
            print(f"{rec.run_id}  {rec.terminal_state}  final_message={rec.final_message_available} "
                  f"artifacts={len(rec.artifacts)} deviations={len(rec.deviations)}")
    except op.OperatorError as e:
        print("not imported; fix these and run it again:" if a.action == "import" else "no pack made:")
        for problem in e.problems:
            print(f"  - {problem}")
        return 1


def get_system(root: Path, sid: str):
    p = root / "systems" / f"{sid}.yaml"
    if not p.exists():
        sys.exit(f"no system manifest {p}")
    return load_system(p)


def cmd_catalog(a):
    root, _, _ = paths(a)
    ts = catalog.generate(root / "DESIGN.md", root / "tasks/catalog")
    core = [t for t in ts if t.track == "core"]
    print(f"wrote {len(ts)} task manifests ({len(core)} core, {len(ts) - len(core)} PI) to tasks/catalog (status=draft)")
    print(f"{sum(1 for t in ts if t.placeholders)} contain unpinned placeholders")


def cmd_status(a):
    root, cust, dirs = paths(a)
    tasks = load_tasks(dirs)
    shown = [tasks[a.task]] if a.task else [t for t in tasks.values() if a.track in ("all", t.track)]
    ready = 0
    for t in sorted(shown, key=lambda t: t.id):
        try:
            b = admission.blockers(t, find_rubric(t, [d for d in reversed(dirs)]), root / "tasks", a.tier)
        except FileNotFoundError as e:
            b = [str(e)]
        ready += not b
        if a.task or a.verbose:
            print(f"{t.id:5} {t.type} {t.work_shape or '-':8} {t.split:10} " + ("ADMITTED" if not b else f"{len(b)} blockers"))
            for x in b if a.task else []:
                print("    -", x)
    print(f"\n{ready}/{len(shown)} tasks pass admission for tier {a.tier}")


def cmd_allocate(a):
    root, cust, _ = paths(a)
    if not cust:
        sys.exit("--custodian-dir is required: held-out manifests must live outside this repo")
    ts = [t for t in load_tasks([root / "tasks/catalog"]).values()]
    alloc = splits.allocate(ts, a.seed)
    leaks = splits.check_family_leakage(ts, alloc)
    if leaks:
        sys.exit("leakage: " + "; ".join(leaks))
    splits.write_split(root / "tasks", root / "tasks/catalog", cust, alloc)
    print(json.dumps({k: alloc[k] for k in ("seed", "held_out_types", "held_out_breadth")}))
    print(f"dev manifests -> {root / 'tasks/dev'} ; held-out manifests and allocation -> {cust}")
    print("Do not commit the custodian directory. Keep prompts, keys and source manifests out of agent-accessible workspaces.")


def cmd_systems(a):
    root, _, _ = paths(a)
    if a.action == "preflight":
        return _systems_preflight(a, root)
    if a.action == "matrix":
        from .capabilities import render
        ids = a.systems.split(",") if a.systems else [load_system(p).id for p in sorted((root / "systems").glob("*.yaml"))
                                                      if load_system(p).schema_version >= 3]
        print(render(ids))
        return
    for p in sorted((root / "systems").glob("*.yaml")):
        s = load_system(p)
        print(f"{s.id:22} {s.mode:8} verified={s.verified!s:5} model={s.model_routing} plan={s.tier_plan}")


def _systems_preflight(a, root: Path) -> int:
    """The adapter's checks for one system, and its capability-matrix row started if it has none."""
    from .capabilities import load_row, save_row, start_row
    s = get_system(root, a.system)
    problems = ADAPTERS[s.adapter]().preflight(s) if s.mode == "adapter" else []
    print("\n".join(f"- {p}" for p in problems) or "adapter checks: ready")
    if load_row(s.id) is None:
        reason = ("operator-run: the operator fills it from the dry run (CP1)" if s.mode == "operator"
                  else "not yet checked: fill from a live run, the dry run or the M9 UI driver")
        print(f"capability row started: {save_row(start_row(s.id, reason))}")
    return 1 if problems else 0


def cmd_preflight(a):
    root, _, _ = paths(a)
    s = get_system(root, a.system)
    problems = []
    if not s.verified:
        problems.append("configuration not verified (record Phase 0 evidence and set verified: true)")
    if s.mode == "adapter":
        ad = ADAPTERS[s.adapter]()
        problems += ad.preflight(s)
        if a.live and hasattr(ad, "check_live") and not problems:
            problems += ad.check_live(s)
    else:
        problems.append("operator mode: verify uploads, downloads, visible sources and complete final message with a smoke fixture")
    print("\n".join(f"- {p}" for p in problems) or "ready")
    return 1 if problems else 0


def cmd_browser_login(a):
    root, _, _ = paths(a)
    s = get_system(root, a.system)
    if s.adapter != "browser":
        sys.exit(f"{s.id} does not use the browser adapter")
    print(f"saved login state -> {browser_login(s)} (mode 600; keep it out of the repo)")


def runs_dir_for(root: Path, task, system) -> Path:
    """Eval v2 runs live in the data home (``~/.cueval/data/runs``); legacy runs stay under the repo root."""
    return home().data / "runs" if is_v2(task, system) else root / "runs"


def cmd_run(a):
    root, cust, dirs = paths(a)
    tasks = load_tasks(dirs)
    t = tasks[a.task]
    s = get_system(root, a.system)
    if s.mode != "adapter":
        sys.exit(f"{s.id} is operator-run: use `cueval operator-pack` then `cueval import`")
    rubric = find_rubric(t, list(reversed(dirs)))
    adapter = ADAPTERS[s.adapter]()
    try:
        adapter.prepare(s, interactive=not a.no_login_prompt)  # browser: get a person to sign in, off the clock
    except RuntimeError as e:
        sys.exit(str(e))
    for rep in range(1, a.repeats + 1):
        rec = run_live(t, rubric, s, adapter, a.tier, rep, runs_dir_for(root, t, s), root / "tasks",
                       allow_draft=a.allow_draft, allow_unverified=a.allow_unverified)
        print(f"{rec.run_id}  {rec.terminal_state}  final_message={rec.final_message_available} artifacts={len(rec.artifacts)}")


def cmd_operator_pack(a):
    root, cust, dirs = paths(a)
    t = load_tasks(dirs)[a.task]
    s = get_system(root, a.system)
    sheet, template = operator_sheet(t, s, a.tier, a.repeat, root / "tasks")
    out = Path(a.out) / f"{slug(t.id)}__{slug(s.id)}__{a.tier}__r{a.repeat}"
    (out / "artifacts").mkdir(parents=True, exist_ok=True)
    (out / "OPERATOR_SHEET.md").write_text(sheet)
    (out / "capture.yaml").write_text(template)
    print(f"operator sheet and capture template -> {out}")


def cmd_import(a):
    root, cust, dirs = paths(a)
    cap, raw = load_capture(Path(a.capture))
    t = load_tasks(dirs)[cap["task_id"]]
    s = get_system(root, cap["system_id"])
    rec = finalize(t, s, cap["tier"], int(cap.get("repeat", 1)), raw, runs_dir_for(root, t, s))
    print(f"{rec.run_id}  {rec.terminal_state}  final_message={rec.final_message_available} artifacts={len(rec.artifacts)} late={sum(x.late for x in rec.artifacts)}")


def _role(panel, cfg, role):
    want = (cfg.get("roles") or {}).get(role)
    ids = want if isinstance(want, list) else [want]
    found = [j for j in panel if j.id in ids]
    return found if isinstance(want, list) else (found[0] if found else None)


_SESSIONS: dict[str, object] = {}


def _adapter_session(system):
    """One signed-in session per system for the whole scoring pass."""
    if system.id not in _SESSIONS:
        adapter = ADAPTERS[system.adapter]()
        adapter.prepare(system, interactive=False)
        _SESSIONS[system.id] = adapter.session
    return _SESSIONS[system.id]


def release_gate(root, rid, task, rubric, system, panel, cfg, bundle):
    """Support on re-fetch, visual review, agent judge and explicit expectations for one run (PLAN section 1.2)."""
    from .citation_support import check_bundle
    from .judges import agent_judge
    from .validators.visual import review_bundle
    normalized = normalized_view(bundle)
    gate = {"support": {}, "visual": {}, "agent": {}, "expectations": []}
    if task.data_sources.mode != "none" and _role(panel, cfg, "citation_support"):
        gate["support"] = check_bundle(bundle, normalized, _role(panel, cfg, "citation_support"), root / "judgments" / "pages")
    expected = task.expect.slide_count if task.expect else None
    gate["visual"] = review_bundle(bundle, expected, _role(panel, cfg, "visual"))
    agent = _role(panel, cfg, "agent")
    final = (bundle / "final_message.md").read_text() if (bundle / "final_message.md").exists() else ""
    if agent and task.scope and task.scope.fixture_folder:
        plugins = Path(system.adapter_args.get("plugins_dir", root.resolve().parents[1] / "plugins/computer"))
        gate["agent"] = agent_judge.judge_folder_task(agent, plugins, task.scope.fixture_folder, task.prompt, final, rubric.answer_key_notes)
    elif agent and task.scope and task.scope.matter_id:
        stored = json.loads((root / "runs" / rid / "raw" / "run.json").read_text()) if (root / "runs" / rid / "raw" / "run.json").exists() else {}
        cited = [c for c in ((stored.get("run") or {}).get("checkpoint") or {}).get("citations", []) if c.get("origin") == "matter"]
        gate["agent"] = agent_judge.judge_matter_task(agent, _adapter_session(system), task.scope.matter_id, cited, task.prompt, final, rubric.answer_key_notes)
    run = RunRecord.model_validate_json((root / "runs" / rid / "run.json").read_text())
    gate["expectations"] = expectation_failures(task, run, normalized, gate["visual"])
    return gate


def cmd_score(a):
    root, cust, dirs = paths(a)
    tasks = load_tasks(dirs)
    run_ids = [a.run] if a.run else [p.parent.name for p in sorted((root / "runs").glob("*/run.json"))]
    panel, cfg = load_panel(Path(a.judges))
    for rid in run_ids:
        out = root / "scores" / f"{rid}.json"
        if out.exists() and not a.force:
            continue
        run = RunRecord.model_validate_json((root / "runs" / rid / "run.json").read_text())
        if run.terminal_state == "evaluator_invalid":
            print(f"{rid}: evaluator_invalid, excluded")
            continue
        t, s = tasks[run.task_id], get_system(root, run.system_id)
        rubric = find_rubric(t, list(reversed(dirs)))
        bundle = root / "runs" / rid / "bundle"
        validation = validate_bundle(bundle, [r.model_dump() for r in t.required_artifacts], extract_text)
        nodeliv = not run.final_message_available and not any(x.graded for x in run.artifacts)
        panel_result = {} if nodeliv else judge_run(t, rubric, run, root / "runs" / rid, s, panel, validation, root / "judgments", a.check_citations)
        ap = root / "adjudications" / f"{rid}.yaml"
        adj = yaml.safe_load(ap.read_text()) if ap.exists() else None
        gate = None
        if a.profile == "release_gate":
            gate = {} if nodeliv else release_gate(root, rid, t, rubric, s, panel, cfg, bundle)
        sc = score_run(t, rubric, run, panel_result, validation, adj, panel_result.get("versions"), gate)
        out.parent.mkdir(exist_ok=True)
        out.write_text(sc.model_dump_json(indent=2))
        print(f"{rid}: quality={sc.final_quality} usable={sc.usable} human_review={'yes' if sc.needs_human and sc.provisional else 'no'}"
              + ("" if sc.usable else f"  ({'; '.join(sc.usable_failures)[:120]})"))


def cmd_run_batch(a):
    root, cust, dirs = paths(a)
    tasks = load_tasks(dirs)
    s = get_system(root, a.system)
    if s.mode != "adapter":
        sys.exit(f"{s.id} is operator-run")
    ids = a.tasks.split(",") if a.tasks else sorted(i for i, t in tasks.items() if (not a.split or t.split == a.split) and i.startswith(a.prefix))
    adapter = ADAPTERS[s.adapter]()
    try:
        adapter.prepare(s, interactive=False)
    except RuntimeError as e:
        sys.exit(str(e))
    for tid in ids:
        t = tasks[tid]
        tier = a.tier if a.tier in t.run.eligible_tiers else t.run.eligible_tiers[-1]
        for rep in range(1, a.repeats + 1):
            try:
                rec = run_live(t, find_rubric(t, list(reversed(dirs))), s, adapter, tier, rep, runs_dir_for(root, t, s), root / "tasks",
                               allow_draft=a.allow_draft, allow_unverified=a.allow_unverified)
                mins = (parse_iso(rec.end_utc) - parse_iso(rec.submit_utc)).total_seconds() / 60
                print(f"{rec.run_id}  {rec.terminal_state}  {mins:.1f} min  artifacts={len(rec.artifacts)}", flush=True)
            except BudgetExceeded:
                raise
            except Exception as e:
                print(f"{tid}: not run ({type(e).__name__}: {str(e)[:200]})", flush=True)


def cmd_pairwise(a):
    from .judges.pairwise import compare, reference_text
    root, cust, dirs = paths(a)
    tasks = load_tasks(dirs)
    panel, cfg = load_panel(Path(a.judges))
    judges = _role(panel, cfg, "pairwise") or []
    against = set(a.against.split(",")) if a.against else None
    # Other systems' latest scored runs of the same task, compared as run bundles.
    rivals = {name: {r["task"]: r for r in sb.latest_rows(root / "runs", root / "scores", tasks, name)}
              for name in (a.against_systems.split(",") if a.against_systems else [])}
    only = set(a.tasks.split(",")) if a.tasks else None
    out_dir = root / "judgments" / "pairwise"
    out_dir.mkdir(parents=True, exist_ok=True)
    for row in sb.latest_rows(root / "runs", root / "scores", tasks, a.system):
        t = tasks[row["task"]]
        if only is not None and t.id not in only:
            continue
        refs = {k: v for k, v in t.references.items() if (against is None and not rivals) or (against and k in against)}
        opponents = {name: rows[t.id]["run"] for name, rows in rivals.items() if t.id in rows}
        if not refs and not opponents:
            continue
        bundle = root / "runs" / row["run"] / "bundle"
        target = out_dir / f"{row['run']}.json"
        results = json.loads(target.read_text()) if target.exists() else {}
        for name, path in refs.items():
            p = Path(path).expanduser()
            if not p.exists():
                print(f"{t.id}: reference {name} missing at {p}")
                continue
            results[name] = compare(judges, t.prompt, normalized_view(bundle), reference_text(p))
            print(f"{t.id} vs {name}: {results[name]['outcome']}")
        for name, run_id in opponents.items():
            if name in results and results[name].get("opponent_run") == run_id:
                continue  # already judged against this very run
            rival = normalized_view(root / "runs" / run_id / "bundle")
            results[name] = {**compare(judges, t.prompt, normalized_view(bundle), rival), "opponent_run": run_id}
            print(f"{t.id} vs {name} ({run_id}): {results[name]['outcome']}", flush=True)
        target.write_text(json.dumps(results, indent=1))


def cmd_scoreboard(a):
    root, cust, dirs = paths(a)
    rows = sb.latest_rows(root / "runs", root / "scores", load_tasks(dirs), a.system, root / "judgments" / "pairwise")
    if a.split:
        rows = [r for r in rows if r["split"] == a.split]
    text = sb.render(rows, a.system, a.title)
    if a.status:
        sb.write_into(Path(a.status), text)
        print(f"scoreboard -> {a.status}")
    else:
        print(text)


def cmd_compare(a):
    from datetime import datetime, timezone

    from .analysis import compare
    from .models import load_system

    root, cust, dirs = paths(a)
    systems = [s.strip() for s in a.systems.split(",") if s.strip()]
    names = {}
    for s in systems:
        manifest = root / "systems" / f"{s}.yaml"
        names[s] = load_system(manifest).display_name if manifest.exists() else s
    before = datetime.fromisoformat(a.before.replace("Z", "+00:00")) if a.before else None
    if before is not None and before.tzinfo is None:
        before = before.replace(tzinfo=timezone.utc)
    tasks = load_tasks(dirs)
    common = compare.one_judge_quality(root, tasks, dirs, a.common_judge) if a.common_judge else None
    data = compare.build(root / "runs", root / "scores", tasks, systems, before, common, a.common_judge or "")
    out = compare.write(Path(a.out) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"), data, names)
    print((out / "compare.md").read_text())
    print(f"comparison -> {out}")


def cmd_sourcing(a):
    from datetime import datetime, timezone

    from .analysis import sourcing

    root, cust, dirs = paths(a)
    panel, cfg = load_panel(Path(a.judges))
    judge = next((j for j in panel if j.id == a.judge), None) if a.judge else _role(panel, cfg, "citation_support")
    if judge is None:
        sys.exit(f"no judge {a.judge or 'for citation_support'} in {a.judges}")

    def instant(text):
        if not text:
            return None
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)

    systems = [s.strip() for s in a.systems.split(",") if s.strip()]
    names = {s: load_system(root / "systems" / f"{s}.yaml").display_name if (root / "systems" / f"{s}.yaml").exists() else s
             for s in systems}
    only = set(a.tasks.split(",")) if a.tasks else None
    data = sourcing.build(root, load_tasks(dirs), systems, judge, instant(a.after), instant(a.before), only)
    out = sourcing.write(Path(a.out) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"), data, names)
    print((out / "sourcing.md").read_text())
    print(f"sourcing -> {out}")


def _rows(a):
    root, cust, dirs = paths(a)
    return load_rows(root / "runs", root / "scores", load_tasks(dirs))


def cmd_analyze(a):
    rows = _rows(a)
    if a.split:
        rows = [r for r in rows if r["split"] == a.split]
    if a.tier:
        rows = [r for r in rows if r["tier"] == a.tier]
    text = rpt.build_report(rows, a.reference, a.resamples, a.seed, a.threshold, a.title)
    out = Path(a.root) / "reports" / f"{slug(a.name)}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text)
    print(f"report -> {out}")


def cmd_tier_corr(a):
    for s, d in rpt.tier_correlation(_rows(a)).items():
        print(f"{s:22} n={d['n_tasks']:3} spearman={d['spearman']:.2f}  {'passes' if d['passes'] else 'FAILS'} the 0.6 gate")


def cmd_budget(a):
    if a.action == "status":
        from .meter import get_meter
        print(get_meter().status(a.by))
        return
    if a.action == "selftest":
        import json as _json
        from . import budget_selftest
        from .meter import get_meter
        meter = get_meter()
        p = budget_selftest.plan(meter, a.model, a.cap)
        print(f"selftest: {budget_selftest.THREADS} threads on openrouter:{a.model} under a ${a.cap:.2f} campaign cap; "
              f"upper bound ${p['bound']:.4f} per call; spends up to ${a.cap:.2f} (real money, real ledger)")
        if a.dry_run:
            return
        result = budget_selftest.run(meter, a.model, a.cap)
        print(_json.dumps(result, indent=1))
        return 0 if result["passed"] else 1
    b = core_budget(a.systems, a.repeats)
    for r in b["rows"]:
        print(f"{r['stage']:24} {r['runs']:4} runs {r['agent_hours']:7.2f} h")
    print(f"{'Core total':24} {b['core_runs']:4} runs {b['core_agent_hours']:7.2f} h")
    print(f"Smoke pass {b['smoke_pass_hours_per_system']} h/system, Standard pass {b['standard_pass_hours_per_system']} h/system")
    print("Not included: " + ", ".join(b["not_included"]))


def cmd_schemas(a):
    from .models import Rubric, RunRecord, ScoreRecord, SystemManifest, Task
    out = Path(a.root) / "schemas"
    out.mkdir(exist_ok=True)
    for name, m in (("task", Task), ("rubric", Rubric), ("system", SystemManifest), ("run", RunRecord), ("score", ScoreRecord)):
        (out / f"{name}.schema.json").write_text(json.dumps(m.model_json_schema(), indent=2))
    print(f"wrote 5 JSON schemas to {out}")


def cmd_plan(a):
    """Randomized paired blocks: each task's systems in a random order (section 5, step 2)."""
    root, cust, dirs = paths(a)
    tasks = load_tasks(dirs)
    ids = a.tasks.split(",") if a.tasks else sorted(i for i, t in tasks.items() if t.split == a.split)
    rng = random.Random(a.seed)
    plan = []
    for tid in ids:
        for rep in range(1, a.repeats + 1):
            order = a.systems.split(",")
            rng.shuffle(order)
            plan.append({"task": tid, "repeat": rep, "tier": a.tier, "system_order": order})
    out = Path(a.out)
    out.write_text(json.dumps({"seed": a.seed, "blocks": plan}, indent=1))
    print(f"{len(plan)} paired blocks -> {out}. Run each block within 24 h; finish the campaign within 48 h; record deviations.")


def main(argv=None):
    p = argparse.ArgumentParser(prog="cueval", description=__doc__)
    p.add_argument("--root", default=".")
    p.add_argument("--custodian-dir", default=None)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, **kw):
        sp = sub.add_parser(name, **kw)
        sp.set_defaults(fn=fn)
        return sp

    add("paths", cmd_paths, help="where code and data live (CUEVAL_HOME, default ~/.cueval)")
    sp = add("contracts", cmd_contracts, help="check contracts, layout and safety rules (quality gate)")
    sp.add_argument("action", choices=["check"]); sp.add_argument("--only", help="comma-separated check names")
    sp = add("operator", cmd_operator, help="operator v2: pack, import, qualify (apps a person runs)")
    sp.add_argument("action", choices=["pack", "import", "qualify"]); sp.add_argument("pack", nargs="?", help="import: the pack folder")
    sp.add_argument("--task"); sp.add_argument("--system"); sp.add_argument("--tier"); sp.add_argument("--repeat", type=int, default=1)
    sp.add_argument("--campaign")
    sp = add("mcp", cmd_mcp, help="sign in once to a system's MCP server (a person approves in the browser)")
    sp.add_argument("action", choices=["login"]); sp.add_argument("--system", required=True)
    sp = add("decover", cmd_decover, help="sign in to a remote Decover target (a person approves in the browser)")
    sp.add_argument("action", choices=["login"]); sp.add_argument("--target", required=True, choices=["local", "stage", "prod"])
    sp = add("targets", cmd_targets, help="read-only check of a Decover target: account, skills version, Computer features")
    sp.add_argument("action", choices=["check"]); sp.add_argument("--target", required=True, choices=["local", "stage", "prod"])
    sp = add("custodian", cmd_custodian, help="held-out custody (custodian role only)")
    sp.add_argument("action", choices=["keygen", "init", "seal", "verify", "counts"])
    sp.add_argument("--out", help="keygen: where to write the passphrase-protected identity")
    sp.add_argument("--recipient", help="init: the custodian's public age recipient (age1…)")
    sp.add_argument("--src", help="seal: folder of plaintext held-out task and rubric files")
    sp.add_argument("--identity", help="verify: the custodian's identity file")
    add("catalog", cmd_catalog, help="generate draft task manifests from DESIGN.md")
    sp = add("status", cmd_status, help="admission gates per task")
    sp.add_argument("--task"); sp.add_argument("--tier", default="long"); sp.add_argument("--track", default="core", choices=["core", "pi", "all"]); sp.add_argument("-v", "--verbose", action="store_true")
    sp = add("allocate", cmd_allocate, help="draw the held-out split with a recorded seed")
    sp.add_argument("--seed", type=int, required=True)
    sp = add("systems", cmd_systems, help="list systems; `systems preflight --system <id>`; `systems matrix`")
    sp.add_argument("action", nargs="?", choices=["preflight", "matrix"]); sp.add_argument("--system")
    sp.add_argument("--systems", help="matrix: comma-separated ids (default: every v2 system)")
    sp = add("preflight", cmd_preflight); sp.add_argument("--system", required=True); sp.add_argument("--live", action="store_true", help="browser adapter: open the page and check selectors")
    sp = add("browser-login", cmd_browser_login, help="sign in once in a visible browser and save the session"); sp.add_argument("--system", required=True)
    sp = add("run", cmd_run, help="run an adapter-driven system")
    sp.add_argument("--task", required=True); sp.add_argument("--system", required=True); sp.add_argument("--tier", required=True, choices=["smoke", "standard", "long"])
    sp.add_argument("--repeats", type=int, default=1); sp.add_argument("--allow-draft", action="store_true"); sp.add_argument("--allow-unverified", action="store_true")
    sp.add_argument("--no-login-prompt", action="store_true", help="unattended: fail instead of opening a browser for sign-in")
    sp = add("operator-pack", cmd_operator_pack)
    sp.add_argument("--task", required=True); sp.add_argument("--system", required=True); sp.add_argument("--tier", required=True); sp.add_argument("--repeat", type=int, default=1); sp.add_argument("--out", default="operator")
    sp = add("import", cmd_import, help="build the run bundle from an operator capture directory"); sp.add_argument("--capture", required=True)
    sp = add("score", cmd_score, help="validate artifacts, judge, and score runs")
    sp.add_argument("--run"); sp.add_argument("--judges", default="judges.yaml"); sp.add_argument("--check-citations", action="store_true"); sp.add_argument("--force", action="store_true")
    sp.add_argument("--profile", default="default", choices=["default", "release_gate"], help="release_gate adds support, visual, agent-judge and expectation checks")
    sp = add("run-batch", cmd_run_batch, help="run many tasks against one adapter-driven system")
    sp.add_argument("--system", required=True); sp.add_argument("--tasks", help="comma-separated task ids"); sp.add_argument("--split", choices=["dev", "held_out"])
    sp.add_argument("--prefix", default="", help="only task ids with this prefix"); sp.add_argument("--tier", default="long", choices=["smoke", "standard", "long"])
    sp.add_argument("--repeats", type=int, default=1); sp.add_argument("--allow-draft", action="store_true"); sp.add_argument("--allow-unverified", action="store_true")
    sp = add("pairwise", cmd_pairwise, help="blind pairwise comparison against each task's reference deliverables")
    sp.add_argument("--system", required=True); sp.add_argument("--against", help="comma-separated reference names"); sp.add_argument("--judges", default="judges.yaml")
    sp.add_argument("--against-systems", help="comma-separated system ids: their latest scored run of each task is the opponent")
    sp.add_argument("--tasks", help="comma-separated task ids to compare (default: every task with a scored run)")
    sp = add("scoreboard", cmd_scoreboard, help="gate and per-task scoreboard; --status writes it into a STATUS.md")
    sp.add_argument("--system", required=True); sp.add_argument("--status"); sp.add_argument("--split"); sp.add_argument("--title", default="Scoreboard")
    sp = add("compare", cmd_compare, help="every task, every system, /10 by use case, with before and after")
    sp.add_argument("--systems", required=True, help="comma-separated system ids; the first is shown before and after")
    sp.add_argument("--before", help="ISO instant: the first system's latest runs before it, beside its latest")
    sp.add_argument("--common-judge", default="google-judge",
                    help="also score every system from this one judge's verdicts ('' for none)")
    sp.add_argument("--out", default="reports/compare")
    sp = add("sourcing", cmd_sourcing, help="how each system sources its answers: standing of cited sources, reading, titles")
    sp.add_argument("--systems", required=True, help="comma-separated system ids")
    sp.add_argument("--tasks", help="only these task ids"); sp.add_argument("--after", help="ISO instant: runs submitted from then")
    sp.add_argument("--before", help="ISO instant: runs submitted before then"); sp.add_argument("--judges", default="judges.yaml")
    sp.add_argument("--judge", help="judge id (default: the citation_support judge)"); sp.add_argument("--out", default="reports/sourcing")
    sp = add("analyze", cmd_analyze, help="write the report")
    sp.add_argument("--reference", default="decover-computer"); sp.add_argument("--split"); sp.add_argument("--tier"); sp.add_argument("--resamples", type=int, default=10_000)
    sp.add_argument("--seed", type=int, default=20261027); sp.add_argument("--threshold", type=float, default=0.10); sp.add_argument("--name", default="report"); sp.add_argument("--title", default="Evaluation report")
    add("tier-correlation", cmd_tier_corr, help="10 vs 30 minute rank correlation gate")
    sp = add("budget", cmd_budget, help="run-count budget (DESIGN section 9); `budget status`: spend against the caps")
    sp.add_argument("action", nargs="?", choices=["status", "selftest"]); sp.add_argument("--by", default="system",
                    choices=["system", "phase", "month", "purpose", "key", "model", "campaign"])
    sp.add_argument("--systems", type=int, default=4); sp.add_argument("--repeats", type=int, default=3)
    sp.add_argument("--cap", type=float, default=1.0, help="selftest: campaign cap in USD")
    sp.add_argument("--model", default="x-ai/grok-4.7", help="selftest: an OpenRouter model listed in config/prices.yaml")
    sp.add_argument("--dry-run", action="store_true")
    add("schemas", cmd_schemas, help="export JSON Schema for the four contracts")
    sp = add("plan", cmd_plan, help="randomized paired run blocks")
    sp.add_argument("--systems", default="codex,claude-cowork,perplexity-computer,decover-computer"); sp.add_argument("--tasks"); sp.add_argument("--split", default="dev")
    sp.add_argument("--tier", default="long"); sp.add_argument("--repeats", type=int, default=1); sp.add_argument("--seed", type=int, default=1); sp.add_argument("--out", default="campaign.json")

    a = p.parse_args(argv)
    return a.fn(a) or 0


if __name__ == "__main__":
    raise SystemExit(main())
