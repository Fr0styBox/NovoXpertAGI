"""Real store: every mixed lesson and the matched clean ones, R and V, restart, failing teacher, gate again, withdrawal, late copy, control copy, rebuild. python -B run17.py [folder]"""
from common17 import *
import shutil, subprocess
from collections import Counter, defaultdict


def main(folder=HERE):
    folder = Path(folder)
    if (folder / "outcome.json").exists():
        raise SystemExit("The store ran already")
    times = {}
    def step(name, worlds="world"):
        t = time.time()
        p = subprocess.run([sys.executable, "-B", str(HERE / "store17.py"), name, str(folder), worlds], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=400)
        if p.returncode:
            raise SystemExit(name + " failed\n" + p.stderr[-2500:])
        times[f"{name} {worlds} {len(times)}"] = round(time.time() - t, 1)
        return json.loads(p.stdout.splitlines()[-1])
    stories, reg, locked, eps = view_of(folder), load(folder / "registry.json"), load(folder / "locked.json")["episodes"], {e["episode"]: e for e in load(folder / "episodes.json")}
    runs = [r for r in rows(folder / "runs.jsonl") if r["checker"] == "truthful" and r["first"] == "rank" and r["second"] is None and (r["grade"] == "mixed" or "clean" in r["kinds"])]
    desks, jobs, asks, cases = {}, {}, {}, defaultdict(dict)
    for r in runs:
        n, ep = r["episode"], eps[r["episode"]]
        if n not in desks:
            desks[n] = desk_of(ep, stories, reg)
        d = desks[n]
        for a in "RV":
            v = r["arms"][a]
            ask_ = [q for q, *_ in v["challenges"]]
            for q in ask_:
                if q not in d.standard:
                    d.extra(q.split(".")[0])
            seen = [u for u, _ in locked[n]["snapshots"][r["snapshot"]]["receipts"]] + ask_
            j = dict(episode=n, snapshot=r["snapshot"], arm=a, grade=r["grade"], pair=ep["pair"], slots=[list(L.slots[s][0]) for s in ep["pair"]], worlds=d.W, receipts=locked[n]["snapshots"][r["snapshot"]]["receipts"], challenges=v["challenges"],
                     expected={x[0]: x[1] for x in v["asked"]}, register={u: x for u, x in reg.items() if u in eps[n]["menu"] + eps[n]["unscreened"] + [eps[n]["prior"]]}, forecasts={q: [d.find(q).ans, [sorted(s) for s in d.find(q).slots]] for q in seen}, replace=a == "R")
            name = f"{n}.{r['snapshot']}.{a}"
            jobs[name] = j
            asks[name] = dict(episode=n, pair=ep["pair"], slots=j["slots"], partial={"+".join(k): v_ for k, v_ in L.partial(ep["pair"]).items()}, replace=a == "R")
    for s in load(folder / "siblings.json"):
        e, q, _ = stories(s["id"])
        cases[s["episode"]][s["id"]] = dict(edges=e, query=q)
    save(folder / "jobs.json", jobs); save(folder / "asks.json", asks); save(folder / "cases.json", cases)
    (folder / "world").mkdir()
    out = dict(learn=step("learn"), challenge=step("challenge"), ask=step("ask"), again=step("regate"), ask_again=step("ask"))
    shutil.copytree(folder / "world", folder / "control")
    out["rebuild"] = step("rebuild")
    out["withdraw"], out["ask_withdrawn"] = step("withdraw"), step("ask")
    out["control"], out["ask_control"] = step("regate", "control"), step("ask", "control")
    out["seconds"] = times
    save(folder / "outcome.json", out)
    # Every disk answer against the table that the in-memory arms used.
    table = {(t["episode"], t["case"], t["rules"]): t["answer"] for t in rows(folder / "tables.jsonl")}
    bad, cells = Counter(), Counter()
    for r in runs:
        for a in "RV":
            n, v, mem = f"{r['episode']}.{r['snapshot']}.{a}", r["arms"][a], r["arms"][a]["served"]
            for when in ("ask", "ask_again", "ask_control"):
                for u, x in out[when][n]["experimental"].items():
                    cells[when] += 1
                    bad[when] += x != table[r["episode"], u, key(mem)]
                for u, x in out[when][n]["committed"].items():
                    cells[when + " committed"] += 1
                    bad[when + " committed"] += x != settle([table[r["episode"], u, key(b)] for b in v["branches"]])
    same = sum(x["same"] for x in out["rebuild"].values())
    checks = dict(branches=len(jobs), cells=dict(cells), different=dict(bad), rebuild_same=[same, len(jobs)], second_gate_pass_writes=sum(x["written"] for x in out["again"].values()), teacher_attempts=max(x["teacher_attempts"] for k in out if k.startswith("ask") for x in out[k].values()),
                  late_copies=dict(Counter(json.dumps(x["late"]) for x in out["withdraw"].values() if x)), seconds=times)
    save(folder / "store-checks.json", checks)
    print(json.dumps(checks))


if __name__ == "__main__":
    main(*sys.argv[1:])
