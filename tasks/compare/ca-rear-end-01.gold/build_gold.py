"""Merge the five research files into one gold list and fold together points that state the same rule."""
import glob, json, re, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, ".")
from harness.judges.panel import load_panel
from harness.compare.grade import ask

G = "tasks/compare/ca-rear-end-01.gold"
pts = []
for f in sorted(glob.glob(f"{G}/parts/*.json")):
    for p in json.load(open(f)):
        p["area"] = f.split("/")[-1][:-5]; pts.append(p)
by_key = {p["key"]: p for p in pts}
real = [p for p in pts if not str(p["must"]).startswith("FALSE:")]

def tokens(p):
    a = p.get("authority") or ""
    t = {"s" + x for x in re.findall(r"§+\s*([\d.]+\d)", a)} | {"b" + x.replace(" ", "") for x in re.findall(r"\b(?:SB|AB) \d+", a)}
    t |= {"c" + x.lower() for x in re.findall(r"\b([A-Z][a-z]{3,}) v\.", a)} | {"i" + x for x in re.findall(r"CACI (?:No\. )?(\d+)", a)}
    return t
groups = defaultdict(list)
for p in real:
    for t in tokens(p):
        groups[t].append(p)
groups = {t: g for t, g in groups.items() if len(g) > 1}
judge = load_panel("judges.openrouter.yaml")[0][0]
INS = """These points all cite the same authority. Find the points that state the SAME rule, so that a report stating one has stated the other. Points about different rules, different subdivisions, different numbers, or a rule versus its exception are NOT the same.
Return {"same": [["key1", "key2"], ...]} listing each set of two or more equivalent points. Return {"same": []} if there are none."""
def run(item):
    t, g = item
    keys = [p["key"] for p in g]
    obj = ask(judge, INS, {"points": [{"key": p["key"], "must": p["must"]} for p in g]}, "note", "none", lambda o: [] if isinstance(o.get("same"), list) else ["no `same` list"])
    return [[k for k in s if k in keys] for s in obj["same"] if isinstance(s, list)]
with ThreadPoolExecutor(8) as pool:
    sets = [s for res in pool.map(run, groups.items()) for s in res if len(s) > 1]
parent = {p["key"]: p["key"] for p in pts}
def find(k):
    while parent[k] != k:
        parent[k] = parent[parent[k]]; k = parent[k]
    return k
PAIR = """Two points from an answer key. Would one sentence in a report that satisfies A also satisfy B, and the other way round?
Differences in wording, level of detail, citation, bill or chapter numbers do not matter. Answer false only if they are about different rules, give different deadlines or amounts, or one is a rule and the other its exception.
Return {"same": true} or {"same": false}."""
pairs = sorted({tuple(sorted((a, b))) for s in sets for i, a in enumerate(s) for b in s[i + 1:]})
def confirm(pair):
    a, b = pair
    obj = ask(judge, PAIR, {"a": {"must": by_key[a]["must"], "detail": by_key[a].get("detail")}, "b": {"must": by_key[b]["must"], "detail": by_key[b].get("detail")}},
              "note", "none", lambda o: [] if isinstance(o.get("same"), bool) else ["need same: true or false"])
    return obj["same"]
with ThreadPoolExecutor(8) as pool:
    ok = [pr for pr, same in zip(pairs, pool.map(confirm, pairs)) if same]
for a, b in ok:   # only pairs confirmed one by one are folded together
    parent[find(b)] = find(a)
print("candidate pairs:", len(pairs), "| confirmed the same:", len(ok))
comp = defaultdict(list)
for p in pts:
    comp[find(p["key"])].append(p)
rank = {"critical": 0, "important": 1, "minor": 2}
out = []
for members in comp.values():
    members.sort(key=lambda p: (not p.get("verified"), rank.get(p["importance"], 3), -len(p.get("evidence") or "")))
    keep = dict(members[0])
    keep["importance"] = min((m["importance"] for m in members), key=lambda i: rank.get(i, 3))
    keep["raised_by"] = sorted({r for m in members for r in (m.get("raised_by") or [])})
    keep["wrong_versions"] = list(dict.fromkeys(w for m in members for w in (m.get("wrong_versions") or [])))
    keep["merged_from"] = [m["key"] for m in members[1:]]
    out.append(keep)
order = {"deadlines": 0, "who_pays": 1, "fault": 2, "damages": 3, "changes": 4, "intake": 5}
out.sort(key=lambda p: (str(p["must"]).startswith("FALSE:"), order.get(p["col"], 9), p["row"], rank.get(p["importance"], 3), p["key"]))
CONTEST = ("res-ipsa", "persike", "quintano", "uim-consent-not-required", "uim-two-year", "parent-medical-claim-not-tolled", "vicarious-liability", "sb577", "sb-577",
           "bystander-claim-unsettled", "child-restraint-no-statutory-bar", "discretionary-immunity", "absence-tolling", "sr1-not-required-for-government")
for n, p in enumerate(out, 1):
    p["id"] = f"P{n:03d}"
    p["contestable"] = any(c in k for k in [p["key"], *p["merged_from"]] for c in CONTEST)
json.dump(out, open(f"{G}/gold.json", "w"), indent=1, ensure_ascii=False)
cost = sum(u.get("cost") or 0 for u in judge.usage)
print(f"in {len(pts)} | groups judged {len(groups)} | duplicate sets {len(sets)} | out {len(out)} | merged away {len(pts) - len(out)} | judge cost ${cost:.3f}")
for members in list(comp.values()):
    if len(members) >= 3:
        print("  merged x%d:" % len(members), [m["key"][:44] for m in members][:4])
