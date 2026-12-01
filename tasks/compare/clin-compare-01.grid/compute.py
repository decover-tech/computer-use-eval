#!/usr/bin/env python3
"""Recompute every calculated figure in gold.json for clin-compare-01 (stdlib only).

Reads the cells of gold.json, then writes back:
  * computed cells (cells that carry a "computed" key: value derived from counts in `components`);
  * derived[].value from derived[].formula;
  * rankings[].order (and rankings[].values).
Run:  python3 compute.py            (rewrites gold.json in place)
      python3 compute.py --check    (recomputes and fails if anything stored differs)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "gold.json")


def main():
    check = "--check" in sys.argv
    gold = json.load(open(PATH, encoding="utf-8"))
    before = json.dumps(gold, sort_keys=True)
    cells = {(c["entity"], c["attribute"]): c for c in gold["cells"]}
    entities = [e["key"] for e in gold["entities"]]
    ctxs = {c["key"]: c for c in gold["context_points"]}

    # 1. computed cells (percentages from registry counts)
    for c in gold["cells"]:
        if c.get("computed"):
            k = c["components"]
            c["value"] = round(100.0 * k["active_n"] / k["active_N"], 1)
            k["placebo"] = round(100.0 * k["placebo_n"] / k["placebo_N"], 1)

    def cell(ref):
        ent, att = ref.split(".", 1)
        return cells[(ent, att)]["value"]

    def comp(ref, name):
        ent, att = ref.split(".", 1)
        return cells[(ent, att)]["components"][name]

    def ctx(key, name):
        return ctxs[key]["values"][name]

    placebo_ge5 = [comp(e + ".ge5_active_label", "placebo") for e in entities]
    env = {"__builtins__": {}, "cell": cell, "comp": comp, "ctx": ctx, "max": max, "min": min,
           "placebo_ge5": placebo_ge5}

    # 2. derived figures
    dvals = {}
    for d in gold["derived"]:
        v = eval(d["formula"], env)  # formulas are written in this repository, not user input
        d["value"] = round(v, 2)
        dvals[d["key"]] = d["value"]

    # 3. rankings
    def metric(by, e):
        if by == "disc_ae_excess":
            return round(cell(e + ".disc_ae_active_label") - comp(e + ".disc_ae_active_label", "placebo"), 2)
        if by.startswith("derived:"):
            return dvals[by.split(":", 1)[1] + "_" + e]
        return cell(e + "." + by)

    for r in gold["rankings"]:
        vals = {e: metric(r["by"], e) for e in entities}
        order = sorted(entities, key=lambda e: vals[e], reverse=(r["direction"] == "descending"))
        r["order"] = order
        r["values"] = {e: vals[e] for e in order}

    after = json.dumps(gold, sort_keys=True)
    if check:
        if before != after:
            sys.exit("gold.json is out of date: run compute.py")
        print("OK: stored values match recomputation")
        return
    json.dump(gold, open(PATH, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for d in gold["derived"]:
        print("%-38s %8.2f %s" % (d["key"], d["value"], d["unit"]))
    for r in gold["rankings"]:
        print(r["key"], "->", ", ".join("%s (%s)" % (e, r["values"][e]) for e in r["order"]))


if __name__ == "__main__":
    main()
