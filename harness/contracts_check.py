"""``cueval contracts check``: every contract, layout and safety rule the quality gates rely on.

Each check returns (ok, lines). The command fails if any check fails, so a commit can be
gated on it. Checks never print secret values: a secret-pattern hit names the file and
the kind of secret only.
"""
from __future__ import annotations

import ast
import hashlib
import re
import subprocess
from pathlib import Path
from typing import Callable

from pydantic import ValidationError

from .analysis import scoreboard as sb
from .contracts import Budgets, CapabilityCatalog, Prices, Suite, Targets, load_model
from .home import Home, home
from .models import RunRecord, ScoreRecord, load_rubric, load_system, load_task
from .runner import load_tasks

REPO = Path(__file__).resolve().parents[1]
LEGACY_TASK_DIRS = ("tasks/catalog", "tasks/dev", "tasks/decover")
V2_TASK_DIRS = ("tasks/suite-v1",)

#: Config files and their schemas. A config file without a schema fails the check.
CONFIG_SCHEMAS: dict[str, type] = {"budgets.yaml": Budgets, "prices.yaml": Prices, "targets.yaml": Targets,
                                   "ux_capabilities.yaml": CapabilityCatalog}

#: Patterns .gitignore must contain: results, captures, sign-ins and tools never reach git.
REQUIRED_IGNORES = ("runs/", "scores/", "judgments/", "reports/v2/", "operator/", ".venv/", ".tools/")

#: Staged paths that must never be committed.
FORBIDDEN_STAGED = re.compile(
    r"^(runs|scores|judgments|operator|adjudications|auth|\.tools)/|^reports/v2/|(^|/)\.env$|\.age$|\.key$")

#: Secret shapes. Test fixtures use obvious sentinels ("SENTINEL-…") that match none of these.
SECRET_PATTERNS = {
    "anthropic key": re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}"),
    "openrouter key": re.compile(r"sk-or-v1-[A-Za-z0-9]{20,}"),
    "openai key": re.compile(r"sk-(?!ant-|or-)(proj-)?[A-Za-z0-9_-]{32,}"),
    "google key": re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    "jwt": re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "age identity": re.compile(r"AGE-SECRET-KEY-1[0-9A-Z]{20,}"),
}

Result = tuple[bool, list[str]]

# --- unmetered-call scan ------------------------------------------------------------------
#: Model hosts may appear only in the meter: every model call goes through it.
MODEL_HOSTS = ("api.anthropic.com", "api.openai.com", "generativelanguage.googleapis.com", "openrouter.ai",
               "api.perplexity.ai", "api.x.ai", "api.mistral.ai", "api.deepseek.com", "api.groq.com", "api.cohere")
#: Vendor SDKs would bypass the meter's pricing and caps: never imported.
MODEL_SDKS = ("anthropic", "openai", "google.genai", "google.generativeai", "mistralai", "cohere", "groq", "xai", "litellm")
#: Modules that may open network connections, and why (none of them calls a model).
NETWORK_ALLOWED = {
    "harness/meter.py": "the model transport",
    "harness/adapters/decover_api.py": "the Decover product API (its spend is recorded as an external cost)",
    "harness/adapters/decover_chat.py": "the Decover chat stream (its spend is recorded as an external cost)",
    "harness/citation_support.py": "re-fetches cited pages",
    "harness/sources.py": "resolves cited URLs and DOIs",
    "harness/targets.py": "Decover device sign-in and read-only target checks",
    "harness/mcp_client.py": "vendor MCP servers (Replit, Perplexity Computer), their OAuth sign-in, and the published pages and asset downloads they return (credits recorded as an external cost)",
}
NETWORK_MODULES = ("urllib.request", "http.client", "socket", "ssl", "httpx", "requests", "aiohttp", "websockets", "urllib3",
                   "ftplib", "smtplib", "xmlrpc.client", "asyncio.streams", "grpc")
#: Bare packages whose network submodules are reachable as attributes once anything has loaded them
#: (``import urllib`` then ``urllib.request.urlopen``): flagged like the submodules themselves.
NETWORK_PACKAGES = ("urllib", "http", "xmlrpc")
#: Browser automation can reach any site, including competitor apps (vendor terms): listed modules only.
BROWSER_ALLOWED = {"harness/adapters/browser.py": "Decover web UI and permitted drivers", "harness/citation_support.py": "renders cited pages"}
#: Processes that may spend money (the Codex CLI) or touch the system: listed modules only.
SUBPROCESS_ALLOWED = {
    "harness/adapters/codex.py": "the Codex CLI (usage recorded as an external cost)",
    "harness/adapters/decover_api.py": "the desktop app's run manager (local runs)",
    "harness/validators/artifacts.py": "LibreOffice conversion", "harness/validators/visual.py": "pdftoppm rendering",
    "harness/judges/agent_judge.py": "builds local fixture folders", "harness/contracts_check.py": "git",
    "harness/pins.py": "reads the local backend's git commit (read-only)",
}


def _imported(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Import):
        return [a.name for a in node.names]
    if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
        return [node.module] + [f"{node.module}.{a.name}" for a in node.names]
    if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
        func = node.func
        name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
        if name in ("__import__", "import_module"):  # a dynamic import names its module as a string
            return [node.args[0].value]
    return []


def _network(name: str) -> bool:
    return name in NETWORK_PACKAGES or any(name == s or name.startswith(s + ".") for s in NETWORK_MODULES)


def scan_unmetered(repo: Path = REPO) -> list[str]:
    """Every place a module could call a model, or spend money, outside the meter."""
    problems = []
    for path in sorted((repo / "harness").rglob("*.py")):
        rel = path.relative_to(repo).as_posix()
        for node in ast.walk(ast.parse(path.read_text(), rel)):
            for name in _imported(node):
                if any(name == s or name.startswith(s + ".") for s in MODEL_SDKS):
                    problems.append(f"{rel}:{node.lineno}: imports the vendor SDK {name}")
                elif _network(name) and rel not in NETWORK_ALLOWED:
                    problems.append(f"{rel}:{node.lineno}: opens network connections ({name}) outside the allow-list")
                elif name.split(".")[0] == "playwright" and rel not in BROWSER_ALLOWED:
                    problems.append(f"{rel}:{node.lineno}: drives a browser ({name}) outside the allow-list")
                elif name.split(".")[0] == "subprocess" and rel not in SUBPROCESS_ALLOWED:
                    problems.append(f"{rel}:{node.lineno}: starts processes ({name}) outside the allow-list")
            # The scanner itself names the hosts only to look for them.
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and rel not in ("harness/meter.py", "harness/contracts_check.py"):
                hit = next((h for h in MODEL_HOSTS if h in node.value), None)
                if hit:
                    problems.append(f"{rel}:{node.lineno}: names the model host {hit} outside harness/meter.py")
    return sorted(set(problems))


def check_unmetered(repo: Path = REPO) -> Result:
    problems = scan_unmetered(repo)
    head = "unmetered calls: none (models only through harness/meter.py)" if not problems else f"unmetered calls: {len(problems)}"
    return not problems, [head] + [f"  {x}" for x in problems]


def _load_all(paths: list[Path], loader: Callable) -> tuple[int, list[str]]:
    errors = []
    for p in paths:
        try:
            loader(p)
        except (ValidationError, ValueError, TypeError, KeyError) as e:
            errors.append(f"{p.relative_to(REPO) if p.is_relative_to(REPO) else p}: {str(e).splitlines()[0]}")
    return len(paths), errors


def _load_suite_task(path: Path):
    """A frontier-suite task: every system may receive it, so it must be public or synthetic."""
    task = load_task(path)
    if task.data_class not in ("public", "synthetic"):
        raise ValueError(f"suite tasks must be public or synthetic, got {task.data_class!r}")
    return task


def check_tasks(repo: Path = REPO) -> Result:
    lines, ok = [], True
    for d in LEGACY_TASK_DIRS + V2_TASK_DIRS:
        files = sorted((repo / d).glob("*.yaml"))
        if not files:
            continue
        tasks = [p for p in files if not p.name.endswith(".rubric.yaml")]
        rubrics = [p for p in files if p.name.endswith(".rubric.yaml")]
        n_t, err_t = _load_all(tasks, _load_suite_task if d in V2_TASK_DIRS else load_task)
        n_r, err_r = _load_all(rubrics, load_rubric)
        ok &= not err_t and not err_r
        lines.append(f"{d}: {n_t} tasks, {n_r} rubrics" + ("" if not err_t + err_r else f", {len(err_t + err_r)} invalid"))
        lines += [f"  {e}" for e in err_t + err_r]
    return ok, lines


def _load_labelled_system(path: Path):
    """A manifest whose "Decover" label agrees with what it talks to (the data-class gate never trusts the label)."""
    from .pins import label_problems
    system = load_system(path)
    problems = label_problems(system)
    if problems:
        raise ValueError(problems[0])
    return system


def check_systems(repo: Path = REPO) -> Result:
    n, errors = _load_all(sorted((repo / "systems").glob("*.yaml")), _load_labelled_system)
    return not errors, [f"systems: {n} manifests" + (f", {len(errors)} invalid" if errors else "")] + [f"  {e}" for e in errors]


def check_suites(repo: Path = REPO) -> Result:
    files = sorted((repo / "suites").glob("*.yaml"))
    n, errors = _load_all(files, lambda p: load_model(Suite, p))
    return not errors, [f"suites: {n} files" + (f", {len(errors)} invalid" if errors else "")] + [f"  {e}" for e in errors]


def check_config(repo: Path = REPO) -> Result:
    lines, ok = [], True
    for p in sorted((repo / "config").glob("*.yaml")):
        schema = CONFIG_SCHEMAS.get(p.name)
        if schema is None:
            ok = False
            lines.append(f"config/{p.name}: no schema registered in contracts_check.CONFIG_SCHEMAS")
            continue
        _, errors = _load_all([p], lambda q, s=schema: load_model(s, q))
        ok &= not errors
        lines.append(f"config/{p.name}: " + ("ok" if not errors else errors[0]))
    return ok, lines or ["config: no files yet"]


def check_gitignore(repo: Path = REPO) -> Result:
    present = {line.strip() for line in (repo / ".gitignore").read_text().splitlines()}
    missing = [p for p in REQUIRED_IGNORES if p not in present]
    return not missing, [".gitignore: " + ("ok" if not missing else f"missing {', '.join(missing)}")]


def scan_secrets(text: str) -> list[str]:
    return [kind for kind, rx in SECRET_PATTERNS.items() if rx.search(text)]


def check_staged(repo: Path = REPO) -> Result:
    # NUL-separated: file names may contain spaces (exported artifacts often do).
    out = [p for p in subprocess.run(["git", "diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR"], cwd=repo,
                                     capture_output=True, text=True, check=True).stdout.split("\0") if p]
    problems = [f"forbidden path staged: {p}" for p in out if FORBIDDEN_STAGED.search(p)]
    for p in out:
        blob = subprocess.run(["git", "show", f":{p}"], cwd=repo, capture_output=True, check=True).stdout
        kinds = scan_secrets(blob.decode("utf-8", "replace"))
        problems += [f"{p}: looks like a {k}" for k in kinds]
    return not problems, [f"staged: {len(out)} files" + (f", {len(problems)} problems" if problems else ", clean")] + [f"  {x}" for x in problems]


def _render_scoreboard(h: Home, system: str, split: str | None) -> str:
    """Exactly what ``cueval --root <legacy> scoreboard`` prints, with the repo's own tasks."""
    rows = sb.latest_rows(h.legacy / "runs", h.legacy / "scores", load_tasks([REPO / d for d in LEGACY_TASK_DIRS]),
                          system, h.legacy / "judgments" / "pairwise")
    if split:
        rows = [r for r in rows if r["split"] == split]
    return sb.render(rows, system, "Scoreboard") + "\n"


def check_legacy(h: Home | None = None) -> Result:
    """Every legacy run and score file still loads, and the V1 scoreboard is byte-identical to the golden copy."""
    h = h or home()
    sums = h.legacy_golden / "SHA256SUMS"
    if not (h.legacy / "MANIFEST.json").exists() or not sums.exists():
        return True, ["legacy: no snapshot under CUEVAL_HOME (taken once in M1.1 on the build machine); skipped"]
    n_runs, err_runs = _load_all(sorted((h.legacy / "runs").glob("*/run.json")),
                                 lambda p: RunRecord.model_validate_json(p.read_text()))
    n_scores, err_scores = _load_all(sorted((h.legacy / "scores").glob("*.json")),
                                     lambda p: ScoreRecord.model_validate_json(p.read_text()))
    diffs = []
    golden = [line.split() for line in sums.read_text().splitlines() if line.strip()]
    for digest, name in golden:
        stem = name.removeprefix("scoreboard-").removesuffix(".txt")
        system, split = (stem[:-4], "dev") if stem.endswith("-dev") else (stem, None)
        if hashlib.sha256(_render_scoreboard(h, system, split).encode()).hexdigest() != digest:
            diffs.append(name)
    errors = err_runs + err_scores
    ok = not errors and not diffs
    lines = [f"legacy: {n_runs} runs, {n_scores} scores load" + (f"; {len(errors)} fail" if errors else ""),
             f"legacy: V1 scoreboard {len(golden) - len(diffs)}/{len(golden)} byte-identical to golden"]
    return ok, lines + [f"  {e}" for e in errors[:20]] + [f"  differs: {d}" for d in diffs]


CHECKS: dict[str, Callable[[], Result]] = {
    "tasks": check_tasks, "systems": check_systems, "suites": check_suites, "config": check_config,
    "gitignore": check_gitignore, "staged": check_staged, "unmetered": check_unmetered, "legacy": check_legacy,
}


def run_all(names: list[str] | None = None) -> bool:
    all_ok = True
    for name in names or list(CHECKS):
        ok, lines = CHECKS[name]()
        all_ok &= ok
        print(("ok    " if ok else "FAIL  ") + lines[0])
        for line in lines[1:]:
            print("      " + line)
    print("contracts check: " + ("passed" if all_ok else "FAILED"))
    return all_ok
