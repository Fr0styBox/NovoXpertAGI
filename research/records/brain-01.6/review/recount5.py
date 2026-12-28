"""Merge the parts, write summary.json."""
import json
R = "<WORK>/brain016/review/"; L = json.load(open("<WORK>/brain016/run/locked.json")); p = {}
for i in "1234": p.update(json.load(open(f"{R}recount-{i}.json"))["parts"])
g = json.load(open(R + "recount-mid.json"))["grade"]; q = [s for k, s in L["snapshots"].items() if "both, adaptive" in s["kinds"] and g[k] == "right"]
print("stress attempts graded right: snapshots", len(q), "identical to clean", sum("clean" in s["kinds"] for s in q))
r3 = json.load(open(R + "recount-3.json"))
v = dict(a="fair with changes", b="fair with changes", c="first half fair; second half needs corrected numbers (cache bug)", d="fair as logic, narrow evidence", e="change: 'costs nothing on clean' was not tested", f="fair with context")
t = [sum(x[f] for x in p.values()) for f in ("compared", "mismatches")]
json.dump(dict(comparisons=t[0], mismatches=t[1], parts=p, mismatch_cause="34 retrospective index rows; study16.py caches stories[i, rk] without the slot pair. Fresh rows: 0 mismatches.", retrospective=dict((k, r3[k]) for k in ("locked_rows", "wrong_rows", "spurious", "missing")), verdicts=v, not_recounted=["ranking that chose the donors after a false prior", "world/ database files themselves", "reader output"], compute_seconds=53), open(R + "summary.json", "w"), indent=1)
print(t, {k: x for k, x in p.items() if x["mismatches"]})
