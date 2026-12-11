import json,re,sys
sys.path.insert(0,"/Users/raj/Decover_AI/Repos/computer-use-eval")
import harness.compare.buckets as B
B.points_pass=lambda *a,**k:{}; B.label_pass=lambda *a,**k:{}
R="/Users/raj/Decover_AI/Repos/computer-use-eval/tasks/research-gold/"
n=lambda s:re.sub(r"\s+"," ",s).strip().lower()
for t in sys.argv[1:]:
    g=json.load(open(R+t+"/6-question/gold.json")); A={f["gid"]:f for n in ("agreed","queue") for f in json.load(open(R+t+f"/4-facts/{n}.json")) if f.get("gid")}
    bad=[x["id"] for x in g["gold"]["T"] if n(x["quote"]) not in n(open(R+t+f"/3-pack/evidence/{A[x['gid']]['doc']}.txt").read())]
    cited={x for b in "CFRU" for i in g["gold"][b] for x in i.get("premises",[])+i.get("refuted_by",[])+i.get("facts",[])}|{x for q in g["quality"]["reader_tasks"] for x in q["from"]}|{x["gid"] for x in g["gold"]["T"]}
    ids=[i["id"] for b in g["gold"].values() for i in b]
    try: B.grade(g,{k:v["statement"] for k,v in A.items()},"x",None,1); ok="?"
    except KeyError: ok="ok"
    except Exception as e: ok=f"FAIL {e!r}"
    w=len(open(R+t+"/6-question/QUESTION.txt").read().split())
    nq=sum(x["gid"].startswith("Q") for x in g["gold"]["T"]); print(f"{t}: Q-facts {nq} {dict((b,len(v)) for b,v in g['gold'].items())} words {w} | quote fails {bad} | unknown gids {[x for x in cited if x not in A]} | dup ids {len(ids)-len(set(ids))} | grader {ok}")
