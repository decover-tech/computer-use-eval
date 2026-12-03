"""Grid tasks: figures are compared by code within a tolerance. The judge is a stub; no network."""
import json
import re
from pathlib import Path

from harness.compare import grid

ROOT = Path(__file__).resolve().parent.parent
TASKS = sorted((ROOT / "tasks/compare").glob("*.grid/gold.json"))


def test_tolerance_units_and_accepted_alternatives():
    rel = {"value": 20186, "tolerance": 0.01, "tolerance_type": "relative", "accepted": [{"value": 17585, "label": "adjusted"}]}
    assert grid.matches(rel, 20200) == "primary" and grid.matches(rel, "20,186") == "primary" and grid.matches(rel, 17585) == "accepted"
    assert grid.matches(rel, 16673) is None and grid.matches(rel, None) is None
    assert grid.matches({"value": -3.4, "tolerance": 0.15, "tolerance_type": "absolute"}, "(3.4)") == "primary"
    assert grid.matches({"value": 0, "tolerance": 0.005}, 0) == "primary" and grid.matches({"value": 0, "tolerance": 0.005}, 0.4) is None
    assert grid.matches({"value": "NCT03548935", "tolerance": 0, "tolerance_type": "exact"}, "nct 03548935") == "primary"


def test_every_grid_gold_loads_and_is_consistent():
    assert TASKS
    for f in TASKS:
        t = grid.load_grid(f)
        ids = [x["id"] for x in t["figures"]] + [p["id"] for p in t["points"]]
        assert len(ids) == len(set(ids)), f
        assert len([x for x in t["figures"] if x["kind"] == "cell"]) >= 40 and len(t["gold"]["prompt"].split()) <= 170
        for x in t["figures"]:   # the gold value must match itself, or the tolerance is unusable
            assert grid.matches(x["gold"], x["gold"]["value"]) == "primary", (f, x["id"])


class Stub:
    """Reads values off lines of the form `id = value`, as an honest judge would from a real report."""
    id, usage = "stub", []

    def version(self):
        return "stub:1"

    def complete(self, system, user):
        payload = json.loads(re.search(r"<payload_json>\n(.*?)\n</payload_json>", user, re.S).group(1))
        body = re.search(r"<report>\n(.*)\n</report>", user, re.S).group(1)
        if "figures" in payload:
            out = []
            for f in payload["figures"]:
                m = re.search(rf"^{re.escape(f['id'])} = (.+)$", body, re.M)
                out.append({"id": f["id"], "found": bool(m), "value": json.loads(m.group(1)) if m else None, "basis": "as requested", "quote": m.group(0) if m else ""})
            return json.dumps({"figures": out})
        line = body.splitlines()[0]
        if "rankings" in payload:   # the order is read off a line `id = [keys]`, like any other figure
            out = []
            for r in payload["rankings"]:
                m = re.search(rf"^{re.escape(r['id'])} = (.+)$", body, re.M)
                out.append({"id": r["id"], "found": bool(m), "order": json.loads(m.group(1)) if m else [], "quote": m.group(0) if m else ""})
            return json.dumps({"rankings": out})
        return json.dumps({"points": [{"id": p["id"], "label": "wrong" if p["id"].startswith("T:") and "TRAPPED" in body else "stated", "quote": line} for p in payload["points"]]})


def test_perfect_report_scores_ten_and_a_damaged_one_is_caught():
    t = grid.load_grid(TASKS[0])
    figs = [f for f in t["figures"] if f["verified"]]
    ranks = [p for p in t["points"] if p.get("order")]
    perfect = ("A report with every figure.\n" + "\n".join(f"{f['id']} = {json.dumps(f['gold']['value'])}" for f in figs) + "\n"
               + "\n".join(f"{p['id']} = {json.dumps(p['order'])}" for p in ranks) + "\n")
    g = grid.grade_grid(t, perfect, Stub(), passes=1)
    assert g["overall_provisional"] == 10.0 and g["counts"]["cells"]["wrong"] == 0
    # a ranking with the ends swapped is wrong, one that places only the top three is not yet a ranking, and a missing one is absent
    a, b, c = ranks[:3]
    swapped = perfect.replace(f"{a['id']} = {json.dumps(a['order'])}", f"{a['id']} = {json.dumps(a['order'][::-1])}")
    swapped = swapped.replace(f"{b['id']} = {json.dumps(b['order'])}", f"{b['id']} = {json.dumps(b['order'][:3])}").replace(f"{c['id']} = {json.dumps(c['order'])}\n", "")
    pl = grid.grade_grid(t, swapped, Stub(), passes=1)["points"]
    assert (pl[a["id"]]["label"], pl[b["id"]]["label"], pl[c["id"]]["label"]) == ("wrong", "absent", "absent")
    assert all(pl[p["id"]]["label"] == "stated" for p in ranks[3:])
    cells = [f for f in figs if f["kind"] == "cell" and isinstance(f["gold"]["value"], (int, float))]
    lines = perfect.splitlines()
    for f in cells[:5]:    # five wrong numbers
        lines = [f"{f['id']} = {json.dumps(f['gold']['value'] * 3 + 7)}" if l.startswith(f["id"] + " =") else l for l in lines]
    for f in cells[5:15]:  # ten figures missing
        lines = [l for l in lines if not l.startswith(f["id"] + " =")]
    g = grid.grade_grid(t, "\n".join(lines) + "\nTRAPPED\n", Stub(), passes=1)
    assert (g["counts"]["cells"]["wrong"], g["counts"]["cells"]["absent"]) == (5, 10)
    assert g["counts"]["traps"]["handled"] == 0 and g["counts"]["traps"]["fell_into"] == len(t["gold"]["traps"])
    assert g["overall_provisional"] < 8.5


def test_ranking_requirement_is_short_and_sources_are_classified(tmp_path, monkeypatch):
    t = grid.load_grid(next(f for f in TASKS if "fin-peers" in str(f)))
    r = next(p for p in t["points"] if p["id"].startswith("R:"))
    assert len(r["must"].split()) < 45 and " first and " in r["must"] and r["detail"].startswith("Full order:")
    monkeypatch.setattr(grid.rp, "snapshot", lambda url, d, timeout=0: {"url": url, "access": "ok" if "blog" in url else "blocked", "text": "A blog post about airlines."})

    class J(Stub):
        def complete(self, system, user):
            return json.dumps({"kind": "secondary"}) if user.startswith("Classify this web page") else super().complete(system, user)

    md = "Delta revenue was high. [10-Q](https://www.sec.gov/Archives/x.htm)\n\nUnited did well too. [post](https://blog.example/a)\n\nMore here. [gone](https://dead.example/b)\n"
    g = grid.grade_grid(t, md, J(), passes=1, snap_dir=tmp_path)
    assert g["counts"]["citations_by_kind"] == {"primary": 1, "official": 0, "secondary": 1, "other": 0, "unknown": 1}
    q = next(c for c in g["criteria"] if c["name"] == "Source quality")
    assert (q["passed"], q["total"]) == (1, 2)   # the unreadable page is left out, not counted as bad
