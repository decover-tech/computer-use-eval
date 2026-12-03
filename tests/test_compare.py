"""Block 1 (final-report comparison): offline tests. The judge is a stub; no network is used."""
import json
import re
from pathlib import Path

import pytest

from harness.compare import grade, report as rp, run as crun
from harness.compare.task import load_compare_task
from harness.models import load_yaml

ROOT = Path(__file__).resolve().parent.parent
TASK = load_compare_task(ROOT / "tasks/compare/ca-rear-end-01.yaml")
FIX = ROOT / "tasks/compare/ca-rear-end-01.selftest"
REF = (FIX / "reference.md").read_text()


class StubJudge:
    """Says every item is met and every citation supports, quoting real text, except where told otherwise."""
    id = "stub"

    def __init__(self, not_met=(), bad_quote=(), stated=()):
        self.not_met, self.bad_quote, self.stated = set(not_met), set(bad_quote), set(stated)

    def version(self):
        return "stub:1"

    def complete(self, system, user):
        payload = json.loads(re.search(r"<payload_json>\n(.*?)\n</payload_json>", user, re.S).group(1))
        body = re.search(r"<(report|report_part|source|page)>\n(.*)\n</\1>", user, re.S).group(2)
        quote = next(line for line in body.splitlines() if len(line) > 30 and "[" not in line and "|" not in line)
        if "items" in payload:
            return json.dumps({"items": [{"id": i["id"], "label": "not_met" if i["id"] in self.not_met else "met",
                                          "quote": "words that are not in the report" if i["id"] in self.bad_quote else quote} for i in payload["items"]]})
        if "claims" in payload:
            return json.dumps({"claims": [{"n": c["n"], "label": "supports", "quote": ""} for c in payload["claims"]]})
        if user.startswith("Classify this web page"):
            return json.dumps({"kind": "secondary", "asserted": []})
        if user.startswith("List every statement of law"):
            return json.dumps({"statements": []})
        return json.dumps({"false_claims": [{"id": f["id"], "stated": f["id"] in self.stated, "quote": quote} for f in payload["false_claims"]],
                           "uncited": [], "contradictions": []})


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    monkeypatch.setattr(rp, "snapshot", lambda url, d, timeout=0: {"url": url, "access": "blocked", "http": 403, "text": ""})


def test_task_file_is_well_formed():
    assert TASK.problems() == []
    assert len(TASK.gold_items) == 27 and all(g.evidence and g.source for g in TASK.gold_items)


def test_bucket_matches_host_and_subdomain():
    assert TASK.bucket("https://leginfo.legislature.ca.gov/faces/x") == "A"
    assert TASK.bucket("https://www.dmv.ca.gov/portal/") == "A"
    assert TASK.bucket("https://static.case.law/cal-3d/13/cases/0804-01.json") == "B"
    assert TASK.bucket("https://answers.justia.com/q") == "D"
    assert TASK.bucket("https://example.org/") == "U"


def test_citations_carry_their_statement():
    cites = rp.citations(REF)
    assert len(cites) == 28 and all(len(c["claim"]) >= 15 for c in cites if not c["mention"])
    # the section 998 link sits inside a sentence that the section 3291 link closes
    assert [c["url"][-3:] for c in cites if c["mention"]] == ["998"]
    assert next(c for c in cites if "3291" in c["url"])["claim"].startswith("If the plaintiff makes an offer under Code Civ. Proc. § 998 that")
    alone = rp.citations("Under [Code Civ. Proc. § 335.1](https://a.example/1), the injury action must be filed within two years.")
    assert not alone[0]["mention"] and alone[0]["claim"].endswith("within two years.") and alone[0]["claim"].startswith("Under Code")
    assert "within two years" in cites[0]["claim"] and "335.1" in cites[0]["url"]
    two = rp.citations("Rule one applies here in all cases. [a](https://a.example/1), [b](https://b.example/2)")
    assert two[0]["claim"] == two[1]["claim"]


def test_format_rules_on_reference_and_on_damage():
    # this task asks for no format, but the rules stay available to tasks that do
    assert TASK.format_items == []
    rules = {"FM01": {"sections_in_order": ["summary", "deadline", "fault", "damages", "insurance", "changes", "intake"]},
             "FM02": {"max_words": 2500}, "FM03": {"section_max_words": {"summary": 200}}, "FM04": {"inline_links_only": True}}
    for fid, rule in rules.items():
        assert rp.format_check(rule, REF)[0], fid
    assert not rp.format_check(rules["FM01"], REF.replace("## 4. Damages rules", "## 4. Money"))[0]
    assert not rp.format_check(rules["FM02"], REF + " word" * 2500)[0]
    assert not rp.format_check(rules["FM04"], REF + "\nSee https://example.org/page for more.")[0]
    assert not rp.format_check(rules["FM04"], REF + "\nAs noted above [3].")[0]


def test_numbers_present_ignores_commas_and_partial_matches():
    assert rp.numbers_present({"a": 30000, "b": 10}, "limit is $30,000 within 10 days") == []
    assert rp.numbers_present({"a": 1000}, "over $10,000 only") == ["a"]


def test_same_authority_matches_section_not_host_page():
    a = "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CCP&sectionNum=335.1"
    assert rp.same_authority(a, "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=335.1.&lawCode=CCP")
    assert not rp.same_authority(a, a.replace("335.1", "338"))


def test_reference_scores_full_marks_with_blocked_statute_site(tmp_path):
    g = grade.grade_report(TASK, REF, StubJudge(), tmp_path)
    assert [r["name"] for r in g["criteria"] if r["score"] != 1.0] == []
    assert g["overall_provisional"] == 10.0
    # leginfo is blocked, so those claims were checked against the task's own verified passage
    blocked = [c for c in g["citations"] if "leginfo" in c["url"]]
    assert {c["basis"] for c in blocked if "sectionNum=998" not in c["url"]} == {"gold_evidence"}
    # section 998 is only named inside another citation's sentence, so its support is not judged
    assert [c["label"] for c in blocked if "sectionNum=998" in c["url"]] == ["mention"]
    assert g["reported"]["buckets"]["A"] + g["reported"]["buckets"]["B"] == 28


def test_met_without_a_real_quote_or_number_is_not_met(tmp_path):
    g = grade.grade_report(TASK, REF, StubJudge(bad_quote={"G01"}, not_met={"U04"}, stated={"F03"}), tmp_path)
    assert g["items"]["G01"]["label"] == "not_met" and "quote" in g["items"]["G01"]["note"]
    assert g["items"]["U04"]["label"] == "not_met"
    assert g["reported"]["false_claims_made"] == ["F03"]
    no_limits = REF.replace("$30,000 for injury", "thirty thousand dollars for injury")
    assert "required values" in grade.grade_report(TASK, no_limits, StubJudge(), tmp_path)["items"]["G23"]["note"]


def test_unfetchable_citations_are_not_scored_as_wrong(tmp_path):
    md = "## Summary\nThis briefing covers one rule and nothing else at all.\n\nThe rule is stated in this source for everyone. [x](https://unknown.example/page)\n"
    g = grade.grade_report(TASK, md, StubJudge(), tmp_path)
    acc = next(r for r in g["criteria"] if r["name"] == "Citation accuracy")
    assert g["citations"][0]["label"] == "inaccessible" and acc["score"] is None
    assert g["reported"]["citations_inaccessible"] == 1 and g["reported"]["buckets"]["U"] == 1


def test_every_defect_edit_applies_to_the_reference():
    ids = {i.id for i in (*TASK.judged_items(), *TASK.format_items)}
    for v in load_yaml(FIX / "defects.yaml")["variants"]:
        for old, _ in v["edits"]:
            assert old in REF, (v["name"], old[:50])
        assert set(v["expect"].get("not_met", [])) <= ids
        assert set(v["expect"].get("false_claims", [])) <= {f.id for f in TASK.false_claims}


def test_drop_folder_grades_once_and_scorecard_hides_nothing(tmp_path):
    for product in ("alpha", "beta"):
        d = tmp_path / product / "1"
        d.mkdir(parents=True)
        (d / "report.md").write_text(REF)
    assert len(crun.grade_folder(TASK, tmp_path, StubJudge())) == 2
    assert crun.grade_folder(TASK, tmp_path, StubJudge()) == []
    card = crun.scorecard(TASK, tmp_path)
    assert "| alpha | beta |" in card and "draft" in card
    assert "| Citation accuracy | 15 |" in card and "Followed requested format" not in card


def test_selftest_passes_only_when_defects_are_caught(tmp_path):
    # a judge that approves everything cannot catch the planted content defects
    text, ok = crun.selftest(TASK, FIX, StubJudge(), tmp_path)
    assert not ok and "missed item G02" in text


def test_runner_files_the_report_and_scorecard_shows_time_and_failures(tmp_path):
    from harness.adapters.mock import MockAdapter
    from harness.models import load_system
    good = load_system(ROOT / "systems/mock.yaml")
    bad = good.model_copy(update={"id": "mock-bad", "adapter_args": {"mode": "error"}})
    r1, r2 = crun.run_product(TASK, good, MockAdapter(), tmp_path), crun.run_product(TASK, good, MockAdapter(), tmp_path)
    assert (r1["run"], r2["run"], r1["report"], r1["report_from"]) == ("r1", "r2", True, "final_message")
    assert (tmp_path / "mock/r1/report.md").read_text().startswith("# ca-rear-end-01 deliverable")
    failed = crun.run_product(TASK, bad, MockAdapter(), tmp_path)
    assert failed["state"] == "product_error" and not (tmp_path / "mock-bad/r1/report.md").exists()
    crun.run_product(TASK, bad.model_copy(update={"adapter_args": {"mode": "good"}}), MockAdapter(), tmp_path)
    assert len(crun.grade_folder(TASK, tmp_path, StubJudge())) == 3
    card = crun.scorecard(TASK, tmp_path)
    assert "| Runs that produced no report | 0 | 1 |" in card
    assert "| Product cost (USD, mean per run) | 0.00 | 0.00 |" in card and "Time to finish" in card


def test_decover_adapter_answers_one_question_then_collects_the_markdown(tmp_path, monkeypatch):
    from harness.adapters.decover import DecoverAdapter
    from harness.models import load_system
    monkeypatch.setenv("DECOVER_BASE_URL", "https://decover.invalid/master")
    monkeypatch.setenv("DECOVER_TOKEN", "t")
    states = iter(["running", "waiting_input", "running", "completed"])
    calls = []

    def fake(self, method, path, body=None, timeout=60):
        calls.append((method, path.split("/", 2)[-1] if path else "", body))
        if method == "GET" and path.endswith("format=markdown"):
            return 200, REF.encode()
        if method == "GET":
            s = next(states)
            return 200, json.dumps({"run": {"id": "run1", "status": s, "checkpoint": {"question": {"id": "q1"}} if s == "waiting_input" else {}}}).encode()
        return 200, json.dumps({"run": {"id": "run1", "status": "queued"}}).encode()

    monkeypatch.setattr(DecoverAdapter, "_call", fake)
    system = load_system(ROOT / "systems/decover-computer.yaml")
    system.adapter_args["poll_s"] = 0
    r = crun.run_product(TASK, system, DecoverAdapter(), tmp_path)
    assert (r["state"], r["report"], r["usage"]["run_id"]) == ("completed", True, "run1")
    assert (tmp_path / "decover-computer/r1/report.md").read_text() == REF
    assert calls[0] == ("POST", "", {"goal": TASK.prompt, "effort": "auto", "web": "auto"})
    assert [c for c in calls if c[1] == "answer"][0][2]["question_id"] == "q1" and not [c for c in calls if c[1] == "cancel"]


def test_statement_is_checked_against_all_the_sections_it_names_together(tmp_path, monkeypatch):
    md = "The injury suit must be filed within two years, and a claim against a city within six months (CCP § 335.1; Gov. Code § 911.2).\n\nNothing else here."
    monkeypatch.setattr(grade, "statute_text", lambda task, code, sec, d: (f"text of {code} {sec} " * 5, "official_text") if code == "CCP" else ("", "none"))

    class J(StubJudge):
        def complete(self, system, user):
            if user.startswith("List every statement of law"):
                return json.dumps({"statements": [{"quote": md.split("\n")[0], "sections": [{"code": "CCP", "section": "335.1(a)"}, {"code": "GOV", "section": "911.2"}]}]})
            assert "CCP § 335.1" in user and "lawyer's shorthand" in user
            return json.dumps({"claims": [{"n": 1, "label": "partial", "quote": "", "reason": "six months is not in the source"}]})

    out = grade.authority_pass(J(), TASK, md, tmp_path)
    # one of the two sections could not be read, so "partial" proves nothing and is not counted against the report
    assert [(a["sections"], a["label"], a["sections_read"]) for a in out] == [(["CCP § 335.1", "GOV § 911.2"], "inaccessible", 1)]


def test_majority_of_three_passes_decides_an_item(tmp_path):
    class Flaky(StubJudge):
        n = 0

        def complete(self, system, user):
            out = json.loads(super().complete(system, user))
            if "items" in out and any(i["id"] == "G01" for i in out["items"]):
                Flaky.n += 1
                for i in out["items"]:
                    if i["id"] == "G01" and Flaky.n == 1:
                        i["label"] = "not_met"   # one pass of three disagrees
            return json.dumps(out)

    g = grade.grade_report(TASK, REF, Flaky(), tmp_path, passes=3)
    assert (g["items"]["G01"]["label"], g["items"]["G01"]["votes"]) == ("met", "2/3")
    assert g["reported"]["items_decided_by_split_vote"] == 1 and g["items"]["G02"]["votes"] == "3/3"


def test_collector_picks_the_memo_and_links_numbered_citations(tmp_path):
    from harness.compare.collect import collect
    (tmp_path / "answer.md").write_text("Short summary of the memo [1].\n\n## Sources\n\n- **[1]** [Code](https://a.example/1)\n- **[2]** [Case](https://b.example/2)\n")
    (tmp_path / "memo.md").write_text("# Memo\n\n" + "The injury suit must be filed within two years [1] [2]. " * 30 + "\n\nAn open point [9].\n\nSources\n[1] Code https://a.example/1\n")
    assert collect(tmp_path) == "memo.md"
    md = (tmp_path / "report.md").read_text()
    assert "[1](https://a.example/1) [2](https://b.example/2)" in md and "[9]." in md and "Sources" not in md
    rec = json.loads((tmp_path / "run.json").read_text())
    assert (rec["numbered_citations_linked"], rec["numbered_citations_without_a_source"]) == (60, 1)
    cites = rp.citations(md)
    assert cites[0]["claim"].startswith("The injury suit") and cites[1]["claim"] == cites[0]["claim"]


def test_saved_chat_page_becomes_the_report_with_links_and_tables(tmp_path):
    from harness.compare.collect import collect
    words = " ".join(["figure"] * 160)
    (tmp_path / "chat.html").write_text(f"""<html><body><nav>Chats</nav>
      <div data-message-author-role="user">my question</div>
      <div data-message-author-role="assistant">an earlier short reply</div>
      <div data-message-author-role="assistant"><h2>Answer</h2><p>Delta earned 756 <a href="https://www.sec.gov/x.htm?utm_source=chatgpt.com">10-Q</a>. {words}</p>
        <table><tr><th>Carrier</th><th>Revenue</th></tr><tr><td>Delta</td><td>20,186</td></tr></table></div>
      <script>var a = 1</script></body></html>""")
    assert collect(tmp_path) == "chat.html"
    md = (tmp_path / "report.md").read_text()
    assert "[10-Q](https://www.sec.gov/x.htm)" in md and "| Delta | 20,186 |" in md and "## Answer" in md
    assert "my question" not in md and "earlier short reply" not in md and "var a" not in md and "Chats" not in md


def test_decover_engine_markers_become_links_and_only_the_source_list_is_cut():
    from harness.compare.collect import resolve_numbered
    md = "## A\n\nRates held [E4.2][E7].\n\n## Sources\n\n- [E4] Fed — https://fed.gov/a\n- [E7] BLS — https://bls.gov/b\n\n## What could not be verified\n\n- Nothing [12].\n"
    out, done, left = resolve_numbered(md, md)
    assert "[E4.2](https://fed.gov/a)[E7](https://bls.gov/b)" in out and (done, left) == (2, 1)
    assert "## Sources" not in out and "## What could not be verified" in out
