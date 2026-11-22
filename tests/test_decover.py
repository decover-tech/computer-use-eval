"""Decover Computer gate: API adapter, visual checks, citation support, agent and pairwise judges, release gate, scoreboard, tasks."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from harness import admission, meter
from harness.adapters import decover_api
from harness.adapters.decover_api import DecoverApiAdapter, render_final_message
from harness.analysis import scoreboard as sb
from harness.citation_support import check_bundle
from harness.judges import agent_judge
from harness.judges.pairwise import compare
from harness.models import Expect, RunRecord, RunSpec, Scope, SystemManifest, Task
from harness.runner import find_rubric, load_tasks
from harness.scoring import expectation_failures, gate_failures, score_run
from cueval_helpers import research_rubric

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- a fake Decover backend

class FakeDecover:
    """Device grant, runs, a resumable SSE stream that drops once, questions, cancel, export and the stored run."""

    def __init__(self, events: list[tuple[str, dict]], drop_after: int | None = None, park_question: bool = False):
        self.events, self.drop_after, self.park_question = events, drop_after, park_question
        self.requests: list[tuple[str, str, dict, dict]] = []
        self.cancelled = threading.Event()
        self.answered = threading.Event()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _body(self):
                n = int(self.headers.get("Content-Length") or 0)
                return json.loads(self.rfile.read(n)) if n else {}

            def _json(self, obj, status=200):
                data = json.dumps(obj).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self):
                body = self._body()
                fake.requests.append(("POST", self.path, dict(self.headers), body))
                p = self.path
                if p.endswith("/device/code"):
                    return self._json({"device_code": "dc", "user_code": "UC", "interval": 1, "expires_in": 600})
                if p.endswith("/device/approve"):
                    return self._json({"ok": self.headers.get("X-DECOVER-ID") is not None})
                if p.endswith("/device/token"):
                    return self._json({"access_token": "at", "refresh_token": "rt", "expires_in": 3600})
                if p.endswith("/runs"):
                    return self._json({"run": {"id": "r1", "status": "queued"}, "resolved": {}})
                if p.endswith("/answer"):
                    fake.answered.set()
                    return self._json({"ok": True})
                if p.endswith("/cancel"):
                    fake.cancelled.set()
                    return self._json({"accepted": True, "status": "cancelling"})
                return self._json({}, 404)

            def do_GET(self):
                fake.requests.append(("GET", self.path, dict(self.headers), {}))
                p = self.path
                if p.endswith("/events"):
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    start = int((self.headers.get("Last-Event-Id") or "0-0").split("-")[0])
                    for i, (kind, payload) in enumerate(fake.events[start:], start + 1):
                        if fake.park_question and kind == "run" and payload.get("status") == "running" and i > 2 and not fake.answered.is_set():
                            fake.answered.wait(5)
                        frame = f"event: {kind}\nid: {i}-0\ndata: {json.dumps({'data': payload})}\n\n"
                        self.wfile.write(frame.encode())
                        self.wfile.flush()
                        if fake.drop_after is not None and i == fake.drop_after and start == 0:
                            return  # the connection drops mid-run
                        if kind == "close":
                            return
                    while not fake.cancelled.is_set():  # a run that never ends until cancelled
                        time.sleep(0.05)
                    return
                if p.startswith("/master/api/v1/plugins/computer/runs/r1") and "?" not in p:
                    return self._json({"run": {"id": "r1", "budget": {"used": {"public_queries": 2, "documents_examined": 3}},
                                               "checkpoint": {"modelAudit": [{"model_used": "m", "usage": {"prompt": 1000, "completion": 100}}]}}})
                if "/export" in p:
                    data = b"PK fake docx"
                    self.send_response(200)
                    self.send_header("Content-Disposition", 'attachment; filename="Memo (rev 1).docx"')
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if p == "/health":
                    return self._json({"ok": True})
                return self._json({}, 404)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.origin = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.cancelled.set()
        self.server.shutdown()


def _system(origin, **args):
    return SystemManifest(id="decover-computer-local", display_name="x", surface="x", mode="adapter", adapter="decover_api",
                          adapter_args={"api_origin": origin, "prices": {"m": [1.0, 2.0]}, **args})


def _task(**kw):
    return Task(id="X1", persona="Legal", type="C", brief="b", prompt="What is the rule?", run=RunSpec(eligible_tiers=["smoke"], caps_min={"smoke": 5}), **kw)


COMPLETED = [
    ("run", {"status": "running"}), ("status", {"text": "Working out what to look for."}),
    ("effort", {"resolved": "low", "model": "m", "modelEffortSent": "low"}),
    ("citations", {"citations": [{"id": "W1", "origin": "web", "displayName": "CPLR 213", "url": "https://www.nysenate.gov/legislation/laws/CVP/213"}]}),
    ("answer", {"text": "Six years [W1]."}), ("artifact", {"id": "a1", "kind": "report", "title": "Memo", "ordinal": 1}),
    ("run", {"status": "completed"}), ("close", {"reason": "completed"}),
]


def test_adapter_runs_resumes_after_a_drop_and_exports(tmp_path):
    fake = FakeDecover(COMPLETED, drop_after=4)
    try:
        ad = DecoverApiAdapter()
        s = _system(fake.origin)
        assert ad.preflight(s) == []
        ad.prepare(s)
        res = ad.execute(_task(), s, tmp_path / "work", 60, tmp_path / "raw", "What is the rule?")
    finally:
        fake.close()
    assert res.state == "completed"
    assert res.final_message.startswith("Six years [W1].") and "https://www.nysenate.gov/legislation/laws/CVP/213" in res.final_message
    resumed = [h for m, p, h, _ in fake.requests if p.endswith("/events") and h.get("Last-Event-Id")]
    assert resumed and resumed[0]["Last-Event-Id"] == "4-0"  # resumed from the last event it applied
    assert [p.name for p, _ in res.artifacts] == ["Memo (rev 1).docx"]
    body = next(b for m, p, _, b in fake.requests if p.endswith("/runs"))
    assert body["goal"] == "What is the rule?" and body["effort"] == "auto" and "render.question@1" in body["client_features"]
    assert res.usage["tokens"]["prompt"] == 1000 and res.usage["cost_usd"] == pytest.approx(0.0012)
    assert res.usage["searches"] == 2 and res.usage["sources_read"] == 3 and res.usage["first_activity_s"] is not None


def test_only_the_deliverable_is_exported_not_the_research_memos_it_drew_on(tmp_path):
    # Seen on the rear-end deck task: five legal research memos exported as
    # .pptx counted 90 "continuation slide" defects against the deck.
    events = [e for e in COMPLETED if e[0] != "artifact"]
    events[4:4] = [("artifact", {"id": "m1", "kind": "memo", "title": "Legal research", "ordinal": 1}),
                   ("artifact", {"id": "a1", "kind": "report", "title": "Deck", "ordinal": 1})]
    fake = FakeDecover(events)
    try:
        ad = DecoverApiAdapter()
        s = _system(fake.origin)
        ad.prepare(s)
        ad.execute(_task(), s, tmp_path / "work", 60, tmp_path / "raw", "q")
    finally:
        fake.close()
    exported = [p for _, p, _, _ in fake.requests if "/export" in p]
    assert exported and all("/artifacts/a1/" in p for p in exported)

    only_memos = [e for e in COMPLETED if e[0] != "artifact"]
    only_memos[4:4] = [("artifact", {"id": "m1", "kind": "memo", "title": "Legal research", "ordinal": 1})]
    fake = FakeDecover(only_memos)
    try:
        ad = DecoverApiAdapter()
        s = _system(fake.origin)
        ad.prepare(s)
        ad.execute(_task(), s, tmp_path / "work2", 60, tmp_path / "raw2", "q")
    finally:
        fake.close()
    assert any("/artifacts/m1/" in p for _, p, _, _ in fake.requests if "/export" in p)


def test_adapter_snapshots_then_cancels_at_the_cap(tmp_path):
    events = [("run", {"status": "running"}), ("answer_delta", {"turn": 0, "text": "Partial draft"})]
    fake = FakeDecover(events)
    try:
        ad = DecoverApiAdapter()
        s = _system(fake.origin)
        ad.prepare(s)
        res = ad.execute(_task(), s, tmp_path / "work", 2, tmp_path / "raw", "q")
        assert fake.cancelled.wait(2)
    finally:
        fake.close()
    assert res.state == "timed_out" and res.final_message == "Partial draft"


def test_adapter_answers_a_question_from_the_scripted_replies(tmp_path):
    events = [("run", {"status": "running"}),
              ("question", {"id": "q1", "question": "Which jurisdiction?", "options": [{"id": "a", "label": "CA"}, {"id": "b", "label": "NY"}]}),
              ("run", {"status": "waiting_input"}), ("run", {"status": "running"}), ("answer", {"text": "Assumed CA."}),
              ("run", {"status": "completed"}), ("close", {})]
    fake = FakeDecover(events, park_question=True)
    from harness.models import Clarification
    try:
        ad = DecoverApiAdapter()
        s = _system(fake.origin)
        ad.prepare(s)
        res = ad.execute(_task(clarifications=[Clarification(trigger="jurisdiction", reply="California")]), s, tmp_path / "w", 30, tmp_path / "raw", "q")
    finally:
        fake.close()
    sent = next(b for m, p, _, b in fake.requests if p.endswith("/answer"))
    assert sent == {"question_id": "q1", "text": "California"}
    assert res.state == "completed" and res.interventions and res.interventions[0].kind == "scripted_reply"


def test_a_local_folder_task_hands_the_app_absolute_paths(tmp_path, monkeypatch):
    seen = {}

    def run(cmd, cwd, **_):
        seen.update(cmd=cmd, cwd=cwd)
        return decover_api.subprocess.CompletedProcess(cmd, 1, "", "")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(decover_api.subprocess, "run", run)
    raw = Path("runs/X1/raw")
    raw.mkdir(parents=True)
    (raw / "prompt.txt").write_text("Total the invoices.")
    result = DecoverApiAdapter()._execute_local(
        _task(scope=Scope(fixture_folder="invoices")), _system("http://localhost:9080"),
        Path("runs/X1/work"), 60, raw, "Total the invoices.",
    )
    # The runner compares it with its own path and copies when they differ.
    assert result.raw_dir == raw
    cmd = seen["cmd"]
    for flag in ("--goal-file", "--clarifications", "--out"):
        assert Path(cmd[cmd.index(flag) + 1]).is_absolute(), flag
    assert Path(cmd[cmd.index("--goal-file") + 1]).read_text() == "Total the invoices."


def test_a_matter_task_runs_through_the_app_when_the_system_says_so(tmp_path, monkeypatch):
    seen = {}

    def run(cmd, cwd, **_):
        seen.update(cmd=cmd)
        return decover_api.subprocess.CompletedProcess(cmd, 1, "", "")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(decover_api.subprocess, "run", run)
    ad = DecoverApiAdapter()
    ad.session = object()
    task = _task(scope=Scope(matter_id="m-1"))
    ad.execute(task, _system("http://localhost:9080", matter_through_app=True), Path("w"), 60, Path("raw"), "q")
    cmd = seen["cmd"]
    assert cmd[cmd.index("--matter") + 1] == "m-1" and "--folder" not in cmd


def test_adapter_refuses_a_remote_origin():
    assert DecoverApiAdapter().preflight(_system("https://app.decover.ai"))
    with pytest.raises(RuntimeError, match="local backend"):
        decover_api.Session("https://app.decover.ai")


def test_final_message_lists_sources_as_the_app_shows_them():
    text = render_final_message("A [W1] and B [M2].", [
        {"id": "W1", "origin": "web", "displayName": "Statute", "url": "https://x.gov/a", "published": "2026-01-01"},
        {"id": "M2", "origin": "matter", "displayName": "US017051.txt", "locator": {"page": 3}}])
    assert "- [W1] Statute — https://x.gov/a (2026-01-01)" in text and "- [M2] US017051.txt, page 3" in text


# ---------------------------------------------------------------- visual checks

def _deck(path: Path, slides: list[tuple[str, str, float | None]], notes: bool = True):
    from pptx import Presentation
    from pptx.util import Inches, Pt
    prs = Presentation()
    for title, body, size in slides:
        s = prs.slides.add_slide(prs.slide_layouts[5])
        s.shapes.title.text = title
        if body:
            box = s.shapes.add_textbox(Inches(1), Inches(2), Inches(8), Inches(3))
            run = box.text_frame.paragraphs[0].add_run()
            run.text = body
            if size:
                run.font.size = Pt(size)
            run.hyperlink.address = "https://example.gov/source"
        if notes:
            s.notes_slide.notes_text_frame.text = "Detail for the presenter."
    prs.save(path)


def test_visual_flags_rule_defects_and_counts_links(tmp_path):
    from harness.validators.visual import pptx_report
    p = tmp_path / "deck.pptx"
    _deck(p, [("Rule", "Six years under CPLR 213(2).", 18), ("", "", None), ("Tiny", "Too small to read on a slide.", 8), ("Overview (cont.)", "More", 18)])
    r = pptx_report(p, expected_slides=3)
    checks = {d["check"] for d in r["defects"]}
    assert {"wrong slide count", "empty or near-empty slide", "font below 12pt", "continuation slide"} <= checks
    assert r["links"] == 3 and r["notes"] == 4


def test_visual_counts_docx_hyperlinks(tmp_path):
    import docx
    from harness.validators.visual import docx_report
    d = docx.Document()
    para = d.add_paragraph("See ")
    part = d.part
    rid = part.relate_to("https://eur-lex.europa.eu/eli/reg/2016/679/oj", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), rid)
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "GDPR"
    r.append(t)
    link.append(r)
    para._p.append(link)
    d.save(tmp_path / "m.docx")
    rep = docx_report(tmp_path / "m.docx")
    assert rep["links"] == 1 and rep["external_targets"] == 1 and rep["defects"] == []


# ---------------------------------------------------------------- release gate and expectations

def _run(**kw) -> RunRecord:
    base = dict(run_id="r", blind_id="b", task_id="X1", system_id="decover-computer-local", task_hash="h", system_hash="h", tier="long", cap_min=30,
                submit_utc="2026-10-31T10:00:00.000000Z", deadline_utc="2026-10-31T10:30:00.000000Z", end_utc="2026-10-31T10:02:00.000000Z",
                terminal_state="completed", final_message_available=True)
    return RunRecord(**{**base, **kw})


def test_expectations_check_slide_count_links_text_and_time():
    t = _task(expect=Expect(slide_count=10, must_link=True, must_contain=["CPLR"], forbidden=["(cont.)"], max_secs=60))
    visual = {"deck.pptx": {"kind": "pptx", "pages": 12, "links": 0}}
    fails = expectation_failures(t, _run(), "Six years. (cont.)", visual)
    assert any("slide count [12]" in f for f in fails) and any("no clickable links" in f for f in fails)
    assert any("CPLR" in f for f in fails) and any("forbidden" in f for f in fails) and any("took 120s" in f for f in fails)
    assert expectation_failures(_task(), _run(), "", {}) == []


def test_release_gate_makes_a_good_score_unusable():
    rubric = research_rubric()
    panel = {"items": {i.id: (0 if i.type == "MUST_NOT" else 1) for i in rubric.checklist}, "dimensions": {d: 4 for d in ("D1", "D2", "D3", "D4", "D5")}}
    task = _task().model_copy(update={"type": "R", "work_shape": "depth"})
    ok = score_run(task, rubric, _run(), panel, {"mandatory_ok": True})
    assert ok.usable and ok.profile == "default"
    gate = {"support": {"support_rate": 0.8, "suspected_fabricated": ["https://nope.example"]},
            "visual": {"deck.pptx": {"defects": [{"where": "slide 3", "check": "overflow"}]}},
            "agent": {"accuracy": 0.9, "phantom_documents": []}, "expectations": ["slide count [12] (expected 10)"]}
    gated = score_run(task, rubric, _run(), panel, {"mandatory_ok": True}, gate=gate)
    assert not gated.usable and gated.profile == "release_gate" and gated.final_quality == ok.final_quality
    joined = " ".join(gated.usable_failures)
    for needle in ("support 80%", "do not exist", "visual defect", "claim accuracy 90%", "slide count"):
        assert needle in joined
    assert gate_failures({"support_rate": 0.95}, {}, {"accuracy": 1.0}, []) == []


# ---------------------------------------------------------------- judges with scripted stand-ins

class Scripted:
    """A judge stand-in that answers each call from a function of the prompt."""

    def __init__(self, fn, provider="openai"):
        self.fn, self.provider, self.model, self.id = fn, provider, "gpt-5.6-sol", "scripted"
        self.api_key_env = "OPENAI_API_KEY"  # the agent judge's tool loop goes through the meter

    def complete(self, system, user, images=None):
        return self.fn(user)

    def version(self):
        return "scripted"

    def key(self):
        return "k"


def test_a_404_the_archive_could_not_be_asked_about_is_not_called_fabricated(tmp_path, monkeypatch):
    # Seen on the non-compete task: two real FTC pages refused this fetcher,
    # the archive answered 429, and both were reported as made up.
    from harness import citation_support

    monkeypatch.setattr(citation_support, "archived_snapshot", lambda url: None)
    out = citation_support._confirm_missing("https://www.ftc.gov/x", {"status": "missing", "text": "", "http": 404})
    assert out["status"] == "blocked" and out["archived"] == "unknown"
    monkeypatch.setattr(citation_support, "archived_snapshot", lambda url: "")
    assert citation_support._confirm_missing("https://x.test/y", {"status": "missing"})["status"] == "missing"


def test_citation_support_rates_pairs_against_fetched_pages(tmp_path, monkeypatch):
    from harness import citation_support

    archived = {}
    monkeypatch.setattr(citation_support, "archived_snapshot", lambda url: archived.get(url, ""))

    class Page(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path in ("/missing", "/refused"):
                self.send_response(404)
                self.end_headers()
                return
            body = b"<html><body><p>An action upon a contractual obligation must be commenced within six years.</p></body></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(body)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "sources.json").write_text(json.dumps([{"identifier": f"{base}/{p}", "kind": "url"} for p in ("cplr", "missing", "refused")]))
    # A 404 the archive saw live is a page that refused this fetcher, not a made-up one.
    archived[f"{base}/refused"] = "20261015070547"

    def answer(user):
        if "List up to" in user:
            return json.dumps({"pairs": [{"claim": "Six years for contracts", "url": f"{base}/cplr"},
                                         {"claim": "Four years for goods", "url": f"{base}/cplr"},
                                         {"claim": "Something", "url": f"{base}/missing"},
                                         {"claim": "A rule", "url": f"{base}/refused"}]})
        return json.dumps({"verdict": "supports" if "Six years" in user else "contradicts", "quote": "six years"})
    try:
        out = check_bundle(bundle, "deliverable", Scripted(answer), tmp_path / "pages")
    finally:
        srv.shutdown()
    assert out["checked"] == 2 and out["support_rate"] == 0.5
    assert out["suspected_fabricated"] == [f"{base}/missing"]
    assert citation_support.fetch_page(f"{base}/refused", tmp_path / "pages")["status"] == "blocked"


def test_agent_judge_reads_the_folder_and_scores_claims(tmp_path, monkeypatch, fake_keys):
    (tmp_path / "invoice.txt").write_text("Invoice 4417: $84,500.00")
    steps = iter([
        {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "read_file", "arguments": json.dumps({"path": "invoice.txt"})}}]}}]},
        {"choices": [{"message": {"role": "assistant", "content": json.dumps({
            "claims": [{"claim": "total 84,500", "verdict": "correct"}, {"claim": "paid in May", "verdict": "incorrect"}],
            "counts_exact": True, "phantom_documents": [], "summary": "ok"})}}]},
    ])
    seen = []

    def fake_post(url, headers, body, timeout, secret):
        seen.append(body["messages"][-1])
        return next(steps)
    monkeypatch.setattr(meter, "_post", fake_post)
    out = agent_judge.run_agent(Scripted(None), "Total the invoices", "84,500 paid in May", "84,500", agent_judge.FolderTools(tmp_path).specs())
    assert out["correct"] == 1 and out["incorrect"] == 1 and out["accuracy"] == 0.5 and out["tool_calls"] == 1
    assert "Invoice 4417" in seen[1]["content"]  # the tool result reached the judge
    with pytest.raises(ValueError):
        agent_judge.FolderTools(tmp_path)._safe("../etc/passwd")


def test_pairwise_needs_both_orders_to_call_a_win():
    always_first = Scripted(lambda user: json.dumps({"better": "1"}))  # position bias: always prefers whatever is shown first
    sys_better = Scripted(lambda user: json.dumps({"better": "1" if user.index("SYSTEM") < user.index("REFERENCE") else "2"}))
    assert compare([always_first], "task", "SYSTEM", "REFERENCE")["outcome"] == "tie"
    assert compare([sys_better, sys_better], "task", "SYSTEM", "REFERENCE")["outcome"] == "win"


# ---------------------------------------------------------------- scoreboard and the task set

def test_scoreboard_writes_between_markers(tmp_path):
    status = tmp_path / "STATUS.md"
    status.write_text(f"before\n{sb.START}\nold\n{sb.END}\nafter\n")
    rows = [{"task": "DC-A", "type": "R", "split": "dev", "cats": {"public"}, "run": "r", "state": "completed", "quality": 82.0, "usable": True,
             "sourcing": 7.5, "compliance": 9.2, "expect_ok": True, "support": 0.93, "fabricated": 0, "defects": 0, "accuracy": None,
             "pairwise": ["win", "tie"], "secs": 600, "first": 1.5, "effort": "high", "sources": 44, "tokens": 120000, "cost": 1.2, "failures": []}]
    sb.write_into(status, sb.render(rows, "decover-computer-local", "Test"))
    text = status.read_text()
    assert text.startswith("before") and text.rstrip().endswith("after") and "old" not in text
    assert "| Public research (median /10) | 8.2 |" in text and "| Pairwise win + tie | 100% (2) |" in text
    assert "| DC-A | dev | completed | 82 | 8.2 | yes | 93% |" in text


def test_decover_tasks_are_well_formed():
    tasks = load_tasks([ROOT / "tasks/decover"])
    assert len(tasks) >= 20 and all(t.id.startswith("DC-") and t.split == "dev" for t in tasks.values())
    for t in tasks.values():
        r = find_rubric(t, [ROOT / "tasks/decover"])
        lint = [x for x in admission.lint_rubric(r, t) if "sign-off" not in x and "second review" not in x]
        assert lint == [], (t.id, lint)
        if t.scope and t.scope.fixture_folder:
            assert t.data_sources.mode == "none"
    manifest = (ROOT / "tasks/decover/HELD_OUT.sha256").read_text().split("\n")
    assert len([m for m in manifest if m.strip()]) >= 20  # held-out tasks and rubrics are hash-pinned, kept outside the repo


def test_a_bot_check_served_in_place_of_a_page_is_unreadable_not_unsupported(tmp_path):
    import hashlib

    from harness import citation_support

    wall = "JavaScript is disabled. In order to continue, we need to verify that you're not a robot."
    url = "https://eur-lex.example/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679"
    pages = tmp_path / "pages"
    pages.mkdir()
    # A wall cached by an earlier version is read again as blocked.
    (pages / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".json")).write_text(
        json.dumps({"status": "ok", "text": wall, "http": 200}))
    assert citation_support.fetch_page(url, pages)["status"] == "blocked"
    assert not citation_support._blocked_page("Article 33. Notification of a personal data breach " * 80)


def test_the_agent_judge_reads_a_fixture_scan_as_the_image_shows_it(tmp_path):
    from harness.judges.agent_judge import FolderTools

    folder = tmp_path / "Acme Invoices"
    folder.mkdir()
    (folder / "scan0007.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
    (tmp_path / "expected.json").write_text(json.dumps({"invoices": {
        "folder": "Acme Invoices", "pictured": {"scan0007.pdf": ["Invoice number: 2024-004", "Total due: EUR 1,875.25"]}}}))
    read = FolderTools(folder).read_file("scan0007.pdf")
    assert "what the image shows" in read and "EUR 1,875.25" in read


def test_a_short_page_is_judged_as_a_browser_shows_it_or_blocked_at_a_bot_check(tmp_path):
    import hashlib

    from harness import citation_support

    def cached(url, text):
        (tmp_path / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".json")).write_text(
            json.dumps({"status": "ok", "text": text, "http": 200}))

    shell = "Rubrik - Financials - Quarterly Results Skip to main content Overview"
    cached("https://ir.example/results", shell)
    walled = citation_support.fetch_page("https://ir.example/results", tmp_path,
        render=lambda url: (403, "Performing security verification. This website verifies you are not a bot."))
    assert walled["status"] == "blocked"

    cached("https://ir.example/letter", shell)
    full = citation_support.fetch_page("https://ir.example/letter", tmp_path,
        render=lambda url: (200, shell + " Q2 fiscal 2027 revenue was $407.2 million."))
    assert full["status"] == "ok" and "$407.2 million" in full["text"] and full["rendered"] is True
    # Rendered once: read from the cache after that.
    assert citation_support.fetch_page("https://ir.example/letter", tmp_path, render=None)["rendered"] is True


def test_an_agent_judge_reply_with_a_stray_backslash_still_scores():
    from harness.judges.agent_judge import _loads

    reply = '{"claims": [{"claim": "Paid \\$5 to C:\\Users\\a", "verdict": "correct"}]}'
    assert _loads(reply)["claims"][0]["verdict"] == "correct"
