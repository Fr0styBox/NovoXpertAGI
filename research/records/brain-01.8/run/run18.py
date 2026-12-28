"""Real store: every mixed lesson and the matched clean ones, R and V, restart after every step, guarded asking, gate again, withdrawal, late copy, control copy, rebuild. python -B run18.py [folder]"""
from common18 import *
import shutil, subprocess
from collections import Counter, defaultdict


def main(folder=HERE):
    folder = Path(folder)
    if (folder / "outcome.json").exists():
        raise SystemExit("The store ran already")
    times = {}
    def step(name, worlds="world"):
        t = time.time()
        a = [HERE / "ask18.py", folder, worlds] if name == "ask" else [HERE / "store18.py", name, folder, worlds]
        p = subprocess.run([sys.executable, "-B", *map(str, a)], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=400)
        if p.returncode:
            raise SystemExit(name + " failed\n" + p.stderr[-2500:])
        times[f"{name} {worlds} {len(times)}"] = round(time.time() - t, 1)
        return json.loads(p.stdout.splitlines()[-1])
    stories, tell, reg, locked, eps = view_of(folder), readings(folder), load(folder / "registry.json"), load(folder / "locked.json")["episodes"], {e["episode"]: e for e in load(folder / "episodes.json")}
    runs = [r for r in rows(folder / "runs.jsonl") if r["route"] == "strict" and r["first"] == "rank" and r["second"] is None and (r["grade"] == "mixed" or "clean" in r["kinds"])]
    desks, jobs, asks, cases = {}, {}, {}, defaultdict(dict)
    for r in runs:
        n, ep = r["episode"], eps[r["episode"]]
        if n not in desks:
            desks[n] = desk_of(ep, stories, reg)
        d = desks[n]
        for a in "RV":
            v = r["arms"][a]
            asked = [q for q, *_ in v["challenges"]]
            for q in asked:
                if q not in d.standard:
                    d.extra(q.split(".")[0])
            receipts = locked[n]["snapshots"][r["snapshot"]]["receipts"]
            j = dict(episode=n, snapshot=r["snapshot"], arm=a, grade=r["grade"], pair=ep["pair"], slots=[list(L.slots[s][0]) for s in ep["pair"]], worlds=d.W, receipts=receipts, challenges=v["challenges"], expected={x[0]: x[1] for x in v["asked"]},
                     register={u: reg[u] for u in eps[n]["menu"] + eps[n]["unscreened"] + [eps[n]["prior"]]}, forecasts={q: [d.find(q).ans, [sorted(s) for s in d.find(q).slots]] for q in [u for u, _ in receipts] + asked}, replace=a == "R")
            name = f"{n}.{r['snapshot']}.{a}"
            jobs[name] = j
            asks[name] = dict(episode=n, pair=ep["pair"], slots=j["slots"], partial={"+".join(k): v_ for k, v_ in L.partial(ep["pair"]).items()}, replace=a == "R")
    for s in load(folder / "siblings.json"):
        x = tell(s["id"])
        cases[s["episode"]][s["id"]] = dict(edges=x.edges, evidence=[{k: v[k] for k in ("anchor", "slot", "score") if k in v} for v in x.evidence], query=x.query, sexes=x.sexes)
    language = dict(words={w: list(x) for w, x in L.words.items()}, inverse=L.inverse, slots=[["+".join(k) for k in s] for s in L.slots])
    save(folder / "jobs.json", jobs); save(folder / "asks.json", dict(language=language, jobs=asks)); save(folder / "cases.json", cases)
    (folder / "world").mkdir()
    out = dict(learn=step("learn"), challenge=step("challenge"), ask=step("ask"), again=step("regate"), ask_again=step("ask"))
    shutil.copytree(folder / "world", folder / "control")
    out["rebuild"] = step("rebuild")
    out["withdraw"], out["ask_withdrawn"] = step("withdraw"), step("ask")
    out["control"], out["ask_control"] = step("regate", "control"), step("ask", "control")
    out["seconds"] = times
    save(folder / "outcome.json", out)
    # Every disk answer against the table that the arms in memory used; the withdrawn state of R against V after its first observation.
    table = {(t["episode"], t["case"], t["rules"]): t["by"] for t in rows(folder / "tables.jsonl")}
    bad, cells = Counter(), Counter()
    workers = [k for k in out if k.startswith("ask")]
    for r in runs:
        for a in "RV":
            n, v = f"{r['episode']}.{r['snapshot']}.{a}", r["arms"][a]
            for when in workers:
                got = out[when]["jobs"][n]
                withdrawn = when == "ask_withdrawn" and len(v["challenges"]) > 1
                want = key(r["arms"]["T"]["served"] if withdrawn else v["served"])
                for d in ("A", "D"):
                    for u, x in got["experimental"][d].items():
                        cells[when] += 1
                        bad[when] += x != table[r["episode"], u, want][d]
                    if not withdrawn:
                        for u, x in got["committed"][d].items():
                            cells[when + " committed"] += 1
                            bad[when + " committed"] += x != settle([table[r["episode"], u, key(b)][d] for b in v["branches"]])
    same = sum(x["same"] for x in out["rebuild"].values())
    checks = dict(branches=len(jobs), cells=dict(cells), different=dict(bad), unmatched_workers=sum(any(v for k, v in bad.items() if k.split()[0] == w) for w in workers), workers=len(workers), rebuild_same=[same, len(jobs)], second_gate_pass_writes=sum(x["written"] for x in out["again"].values()),
                  guard=dict(probes_refused=[sum(out[w]["probes"][0] for w in workers), sum(out[w]["probes"][1] for w in workers)], refused_during_import=sum(out[w]["refused_during_import"] for w in workers), attempts_while_answering=sum(out[w]["attempts_while_answering"] for w in workers), full_table_present=any(out[w]["full_table_present"] for w in workers)),
                  late_copies=dict(Counter(json.dumps(x["late"]) for x in out["withdraw"].values() if x)), seconds=times)
    save(folder / "store-checks.json", checks)
    print(json.dumps(checks))


if __name__ == "__main__":
    main(*sys.argv[1:])
