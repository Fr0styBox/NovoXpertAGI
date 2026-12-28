"""Corrected lock and scores. The frozen study16.py kept the study of an old story under (story, learned values) without the slot pair, so two twin pairs could share a result.
Only that key changes. The first run stays as it is; this writes to corrected\\run."""
import sys; sys.path[:0] = ["<WORK>/brain016/run"]
from common16 import *
import types, shutil
ledger.CAP = 10 ** 9                       # the owner allowed the time; the overrun is reported
src = (HERE / "study16.py").read_text(encoding="utf-8")
A, B = "rk = tuple(sorted(s[\"rules\"].items()))", "rk = (tuple(eps[n][\"pair\"]), *sorted(s[\"rules\"].items()))"
assert src.count(A) == 1
m = types.ModuleType("fixed_study16"); m.__file__ = str(HERE / "study16.py"); exec(compile(src.replace(A, B), "study16.py", "exec"), m.__dict__)
T = BASE / "corrected/run"; T.mkdir(parents=True)
for f in ("panel.jsonl", "items.json", "plans.json", "registry.json", "episodes.json", "indexes.json", "siblings.json", "donors.json", "banks.json", "outcome.json"):
    shutil.copy2(HERE / f, T / f)
with ledger("corrected lock and scores, old-story cache"):
    m.lock(T, SEALED)
    import score16
    score16.main(T, SEALED)
a, b = load(HERE / "locked.json"), load(T / "locked.json"); s, t = load(HERE / "scores.json"), load(T / "scores.json"); x, y = load(HERE / "metrics.json"), load(T / "metrics.json")
fresh = lambda rows: [r for r in rows if r["set"] == "fresh"]
old = lambda d: {k: v for k, v in d["scenarios"].items() if v["set"] != "fresh"}
res = dict(attempts_same=a["attempts"] == b["attempts"], snapshots_same=a["snapshots"] == b["snapshots"], fresh_scenarios_same={k: v for k, v in a["scenarios"].items() if v["set"] == "fresh"} == {k: v for k, v in b["scenarios"].items() if v["set"] == "fresh"}, probe_rows_same=s["probes"] == t["probes"], snapshot_rows_same=s["snapshots"] == t["snapshots"], fresh_rows_same=fresh(s["scenarios"]) == fresh(t["scenarios"]), siblings_same=sha(HERE / "siblings.jsonl") == sha(T / "siblings.jsonl"), metrics_changed=[k for k in x if x[k] != y[k]],
           old_rows=[len(old(a)), len(old(b))], old_only_before=len(set(old(a)) - set(old(b))), old_only_after=len(set(old(b)) - set(old(a))), old_content_changed=sum(old(a)[k] != old(b)[k] for k in set(old(a)) & set(old(b))))
save(BASE / "corrected/difference.json", res); print(res)
for g in ("stress", "clean"):
    for arm, v in y["retrospective_indexes"]["alert and both options"][g].items(): print(g, arm, v)
print(y["retrospective_clashes_free"]); print(y["retrospective_mirror_warnings"])
