"""Leak and freeze checks -> leak.json. Uses only file contents, file times, LEDGER.jsonl, FROZEN.json and lock.txt."""
import json, os, re, hashlib, time, sys
sys.dont_write_bytecode = True
from own import WORDS
from collections import Counter
B = "<local>"; R = B + "main/run/"
load = lambda p: json.load(open(p, encoding="utf-8")); T = lambda p: os.path.getmtime(p); iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t))
out = {}
F = load(B + "FROZEN.json")["files"]
out["frozen"] = dict(files=len(F), changed=[p for p, d in F.items() if hashlib.sha256(open(p, "rb").read()).hexdigest() != d], modified_after_freeze=[p for p in F if T(p) > T(B + "FROZEN.json")], at=load(B + "FROZEN.json")["at"], outside_ep1=sum("/ep1/" not in p for p in F))
solver = "<local>"
out["native_solver_frozen"] = solver in F; out["native_solver_modified"] = iso(T(solver)); out["lock_score_sh"] = dict(frozen=B + "lock_score.sh" in F, modified=iso(T(B + "lock_score.sh")))
L = [json.loads(l) for l in open(B + "LEDGER.jsonl", encoding="utf-8")]
main = [r for r in L if r["event"] == "start" and r["at"] >= load(B + "FROZEN.json")["at"]]
first = min(r["at"] for r in main if r["what"].startswith("score ")); out["first_score_start"] = first
names = Counter(r["what"] for r in main); out["main_steps_started_twice"] = {k: v for k, v in names.items() if v > 1}
out["main_steps_failed"] = [r["what"] for r in L if r["event"] == "stop" and r["exit"] and r["n"] in {x["n"] for x in main}]
log = open(B + "main/lock.txt", encoding="utf-8").read() + open(B + "main/lock-22307.txt", encoding="utf-8").read()
gold, ans = load(B + "main/sealed/gold.json"), load(B + "main/sealed/answers.json")
dig = lambda v: hashlib.sha256(json.dumps(v, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
episodes = load(R + "episodes.json")
sib = {s["id"] for s in load(R + "siblings.json")}
out["locks"] = {}
for r in ("21101-B", "21101-A", "21101-S", "22307-B"):
    p = R + f"locked-{r}.json"; x = load(p); keys = Counter(); found = Counter()
    def walk(v):
        if isinstance(v, dict):
            for k, y in v.items():
                keys[k if not re.fullmatch(r"[0-9a-f]{12}(\.[0-9a-f]{10})?|[cs]\d\d(/\w+)?|\d+", k) else "<id>"] += 1; found["sibling"] += k in sib; walk(y)
        elif isinstance(v, list):
            for y in v: walk(y)
        elif isinstance(v, str): found["sibling"] += v in sib
    walk(x["episodes"])
    # all possible replies are listed, not only the true one
    full = all({f["first"] for f in e["flow"]} == {a for a in e["seen"]["standard"][e["prior"]][2] if a} and all(set(f["terms"]) == {a for a in e["seen"]["standard"][f["second"]][2] if a} for f in e["flow"] if f["second"]) for e in x["episodes"].values())
    d = dig(x["episodes"]); reported = re.search(rf"^{r} episodes \d+ digest (\w+)", log, re.M)
    out["locks"][r] = dict(written=iso(T(p)), before_first_score=iso(T(p)) < first, digest_ok=d == x["digest"], digest_equals_lock_log=bool(reported) and d.startswith(reported[1]), field_names=sorted(k for k in keys if k != "<id>" and not k in {"?", "*"} and k not in WORDS), held_out_ids_inside=found["sibling"], every_possible_reply_listed=full)
place = Counter(); tot = 0
for e in episodes:
    for j, d in enumerate(e["domains"]): place[d.index(gold["truth"][e["episode"]][j])] += 1
out["place_of_truth_in_domain_order"] = dict(place)
out["run_item_fields"] = sorted({k for i in load(R + "items.json") for k in i}); out["episode_fields"] = sorted({k for e in episodes for k in e})
out["text_of_lock_code_mentions_sealed"] = [w for w in ("sealed", "gold", "answers", "truth[") if w in open(B + "run/lock19.py", encoding="utf-8").read()]
json.dump(out, open(B + "review/leak.json", "w"), indent=1); print('leak.json written')
