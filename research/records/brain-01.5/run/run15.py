"""After the plans lock: replies, branches in the repaired store, restart, transfer, ablation, withdrawal, replay. python -B run15.py"""
from common15 import *
import shutil, subprocess


def step(name, folder, base=None):
    p = subprocess.run([sys.executable, "-B", str(HERE / "store15.py"), name, str(folder), *([str(base)] if base else [])], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
    if p.returncode:
        raise SystemExit(name + " failed\n" + p.stderr[-2000:])
    return json.loads(p.stdout.splitlines()[-1])


def main(folder=HERE, sealed=SEALED):
    locked = load(folder / "plans.json")
    if digest(locked["plans"]) != locked["digest"] or (folder / "outcome.json").exists():
        raise SystemExit("Plans changed or already run")
    checker, eps, register = load(sealed / "checker.json"), {x["episode"]: x for x in load(folder / "episodes.json")}, load(folder / "registry.json")
    jobs, replies = {}, {}
    for n, p in locked["plans"].items():
        pair, first = eps[n]["pair"], [p["prior"], checker[p["prior"]]]
        spare = next(k for k in sorted(partial(pair)) if K.INVERSE_TYPE[k[0]] != k[1])
        # The other scope holds a rule for the same slot with another value, on its own receipts: a leak would change answers.
        slot = pair[0]
        foreign = [*SLOTS[slot][0], next(v for v in eps[n]["domains"][0] if v != RULES[SLOTS[slot][0]])]
        def job(receipts, also):
            return dict(pair=pair, domains=eps[n]["domains"], receipts=receipts, forecasts=p["forecasts"], unrelated=[*spare, RULES[spare]], foreign=foreign, register={u: register[u] for u in p["forecasts"]}, withdraw=also)
        jobs[n + ".none"] = job([first], None)
        for m, u in enumerate(p["menu"]):
            jobs[f"{n}.q{m}"] = job([first, [u, checker[u]]], u)
            replies[f"{n}.q{m}"] = dict(donor=u, reply=checker[u])
        best = p["warm"]["trace"]["pick"] or p["menu"][0]
        jobs[n + ".all"] = job([first, *([u, checker[u]] for u in p["menu"])], best)      # lifecycle only: rules with more than one independent basis
    save(folder / "jobs.json", jobs); save(folder / "replies.json", replies)
    base, copy = folder / "world", folder / "world-copy"
    base.mkdir()
    out = dict(start=step("start", folder), gate=step("regate", folder))
    save(folder / "states.json", dict(states=out["gate"], digest=digest(out["gate"])))
    rows = {(r := json.loads(l))["id"]: r for l in (folder / "panel.jsonl").read_text().splitlines()}
    items, asks = {i["id"]: i for i in load(folder / "items.json")}, {}
    for t in load(folder / "targets.json"):
        n, i = t["episode"], items[t["id"]]
        a = asks.setdefault(n, dict(pair=eps[n]["pair"], partial={"+".join(k): v for k, v in partial(eps[n]["pair"]).items()}, targets={}))
        a["targets"][t["id"]] = dict(edges=rows[t["id"]]["edges"], query=[i["people"].index(x) for x in i["question"]])
    save(folder / "asks.json", asks)
    out["ask"] = step("ask", folder)
    shutil.copytree(base, copy)
    out["remove"], out["ask_removed"] = step("remove", folder, copy), step("ask", folder, copy)
    out["ask_restored"] = step("ask", folder)
    out["record"] = step("record", folder)                          # both hypotheses of every changed answer, resting on the rule
    out["stale"] = step("stale", folder, copy)                      # new evidence without a new gate pass must not be served
    out["withdraw"] = step("withdraw", folder)                      # a renamed copy first, then the source goes; nothing else is called
    out["ask_withdrawn_before_gate"] = step("ask", folder)
    out["gate_withdrawn"], out["replay"] = step("regate", folder), step("replay", folder)
    out["gate_replayed"], out["ask_withdrawn"] = step("regate", folder), step("ask", folder)
    out["rebuild"] = step("rebuild", folder)
    save(folder / "outcome.json", dict(out, plan_digest=locked["digest"]))


if __name__ == "__main__":
    with ledger("store, restart and transfer"):
        main()
