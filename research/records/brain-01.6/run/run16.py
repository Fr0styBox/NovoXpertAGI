"""Real store, restart, failing teacher, quarantine on a copy, root withdrawal, stale replay, scope. python -B run16.py"""
from common16 import *
import shutil, subprocess


def step(name, folder, base=None):
    p = subprocess.run([sys.executable, "-B", str(HERE / "store16.py"), name, str(folder), *([str(base)] if base else [])], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
    if p.returncode:
        raise SystemExit(name + " failed\n" + p.stderr[-2000:])
    return json.loads(p.stdout.splitlines()[-1])


def main(folder=HERE, sealed=SEALED):
    locked, plans = load(folder / "locked.json"), load(folder / "plans.json")["plans"]
    if digest({k: v for k, v in locked.items() if k != "digest"}) != locked["digest"] or (folder / "outcome.json").exists():
        raise SystemExit("The lock changed or the store ran already")
    eps, register = {x["episode"]: x for x in load(folder / "episodes.json")}, load(folder / "registry.json")
    jobs, which = {}, {}
    for n, e in eps.items():
        pair, tried = e["pair"], locked["attempts"][n]
        spare = next(k for k in sorted(partial(pair)) if K.INVERSE_TYPE[k[0]] != k[1])
        bad = sorted({t["id"] for t in tried if t.get("grade") in ("wrong", "mixed")}, key=lambda k: tie("store", k))
        for name, k in (("clean", next(t["id"] for t in tried if t["kind"] == "clean")), ("wrong", bad[0] if bad else None)):
            if k is None:
                continue
            s = locked["snapshots"][k]
            have = s["rules"].get("0")
            foreign = [*SLOTS[pair[0]][0], next(v for v in e["domains"][0] if v not in (have, RULES[SLOTS[pair[0]][0]]))] if any(v not in (have, RULES[SLOTS[pair[0]][0]]) for v in e["domains"][0]) else [*SLOTS[pair[0]][0], next(v for v in e["domains"][0] if v != have)]
            jobs[f"{n}.{name}"] = dict(pair=pair, domains=e["domains"], receipts=s["receipts"], forecasts={u: plans[n]["forecasts"][u] for u in (plans[n]["prior"], *plans[n]["menu"])}, unrelated=[*spare, RULES[spare]], foreign=foreign, register={u: register[u] for u in (plans[n]["prior"], *plans[n]["menu"])}, withdraw=s["receipts"][-1][0] if len(s["receipts"]) > 1 else None)
            which[f"{n}.{name}"] = k
    save(folder / "jobs.json", jobs)
    base, copy = folder / "world", folder / "world-copy"
    base.mkdir()
    out = dict(snapshots=which, start=step("start", folder), gate=step("regate", folder))
    for b, k in which.items():
        want = {"+".join(SLOTS[jobs[b]["pair"][int(j)]][0]): v for j, v in locked["snapshots"][k]["rules"].items()}
        if out["gate"][b]["rules"] != want:
            raise SystemExit("Store and memory disagree: " + b)
    rows = {(r := json.loads(l))["id"]: r for l in (folder / "panel.jsonl").read_text().splitlines()}
    items, asks = {i["id"]: i for i in load(folder / "items.json")}, {}
    for t in load(folder / "siblings.json"):
        i = items[t["id"]]
        a = asks.setdefault(t["episode"], dict(pair=eps[t["episode"]]["pair"], partial={"+".join(k): v for k, v in partial(eps[t["episode"]]["pair"]).items()}, targets={}))
        a["targets"][t["id"]] = dict(edges=rows[t["id"]]["edges"], query=[i["people"].index(x) for x in i["question"]])
    save(folder / "asks.json", asks)
    out["ask"] = step("ask", folder)
    shutil.copytree(base, copy)
    out["quarantine"], out["ask_quarantined"] = step("remove", folder, copy), step("ask", folder, copy)      # the learned bundle only, every receipt stays
    out["gate_after_quarantine"] = step("regate", folder, copy)     # the receipts are still there: a new gate pass admits the same rule
    out["ask_restored"] = step("ask", folder)
    out["withdraw"] = step("withdraw", folder)
    out["gate_withdrawn"], out["replay"] = step("regate", folder), step("replay", folder)
    out["gate_replayed"], out["ask_withdrawn"] = step("regate", folder), step("ask", folder)
    out["rebuild"] = step("rebuild", folder)
    save(folder / "outcome.json", dict(out, lock_digest=locked["digest"]))
    print("store branches", len(jobs), "teacher attempts", max(x["teacher_attempts"] for x in out["ask"].values()))


if __name__ == "__main__":
    with ledger("store, restart and quarantine"):
        main()
