"""Paid self-test for the grid grader: a reference report written from the gold and a damaged copy.
usage: PYTHONPATH=. python tests/grid_selftest.py <task_id> [judges file]     Needs OPENROUTER_API_KEY."""
import json, sys
from pathlib import Path
from harness.compare import grid
from harness.judges.panel import load_panel

tid = sys.argv[1]
t = grid.load_grid(Path(f"tasks/compare/{tid}.grid/gold.json")); g = t["gold"]
judge = load_panel(sys.argv[2] if len(sys.argv) > 2 else "judges.openrouter.yaml")[0][0]
names = {e["key"]: e["name"] for e in g["entities"]}; attrs = {a["key"]: a for a in g["attributes"]}

def report(change=(), drop=None):
    out = [f"# Comparison ({g['domain']})", "", "Figures are from the primary documents for each entity.", ""]
    for e in g["entities"]:
        out += [f"## {e['name']}", ""]
        for c in g["cells"]:
            if c["entity"] != e["key"] or c.get("value") is None or c["attribute"] == drop or not c.get("verified", True):
                continue
            v = c["value"]
            if (c["entity"], c["attribute"]) in change:
                v = round(v * 1.37 + 3, 4)
            out.append(f"- {attrs[c['attribute']]['name']} ({c.get('period', '')}): {v} {c.get('unit') or attrs[c['attribute']].get('unit', '')}")
        out.append("")
    if change or drop:   # the damaged copy carries the grid only: the other sections restate true values in passing
        return "\n".join(out) + "\n"
    out += ["## Calculated", ""] + [f"- {d['statement']} Value: {d['value']} {d.get('unit', '')}" for d in g["derived"]]
    out += ["", "## Rankings and conclusions", ""] + [f"- {r['statement']}" + (" Order: " + ", ".join(names[k] for k in r["order"]) + "." if r.get("order") else "") for r in g.get("rankings", [])] + [f"- {r['statement']}" for r in g.get("conclusions", [])]
    out += ["", "## Cautions", ""] + [f"- {x['right']}" for x in g["traps"]] + ["", "## Changes and context", ""] + [f"- {x['statement']}" for x in g.get("changes", []) + g.get("context_points", [])]
    return "\n".join(out) + "\n"

num = [c for c in g["cells"] if isinstance(c.get("value"), (int, float)) and c["value"] and c.get("verified", True)]
drop = g["attributes"][-1]["key"]
change = {(c["entity"], c["attribute"]) for c in [c for c in num if c["attribute"] != drop][3::9][:6]}
dropped = sum(1 for c in g["cells"] if c["attribute"] == drop and c.get("value") is not None and c.get("verified", True) and (c["entity"], c["attribute"]) not in change)
ok = True
for name, md, want in (("reference", report(), (0, 0)), ("damaged", report(change, drop), (len(change), dropped))):
    r = grid.grade_grid(t, md, judge, passes=1); c = r["counts"]
    good = (c["cells"]["wrong"], c["cells"]["absent"]) == want and (name != "damaged" or c["derived"]["correct"] == 0) and (name != "reference" or (c["derived"]["wrong"] + c["derived"]["absent"] == 0 and c["traps"]["fell_into"] == 0))
    ok &= good
    if name == "reference":
        print("   criteria below full marks:", [(x["name"], x["passed"], x["total"]) for x in r["criteria"] if x["score"] is not None and x["score"] < 0.999],
              "| points not stated:", [i for i, v in r["points"].items() if v["label"] != "stated"])
    print(f"{tid} {name}: overall {r['overall_provisional']} | cells {c['cells']} (expected wrong/absent {want}) | derived {c['derived']} | traps {c['traps']} | ${r['cost']['usd']:.3f} | {'OK' if good else 'MISMATCH'}")
    if not good:
        for i, x in r["figures"].items():
            if x["label"] != "correct" and (name == "reference" or (i.startswith("C:") and tuple(i[2:].split(":")) not in change and not i.endswith(":" + drop))):
                print("     ", i, x["label"], "got", x["value"], "gold", x["gold"], "|", x["basis"][:50], "|", x["quote"][:90].replace("\n", " "))
sys.exit(0 if ok else 1)
