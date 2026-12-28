"""After the plans lock: replies, durable branches, restart, transfer, removal, withdrawal, replay, duplicate. python -B run14.py"""
from common14 import *
import shutil, subprocess


def step(name, folder, base=None):
    """One fresh process per step."""
    p = subprocess.run([sys.executable, "-B", str(HERE / "store14.py"), name, str(folder), *([str(base)] if base else [])], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
    if p.returncode:
        raise SystemExit(name + " failed\n" + p.stderr[-2000:])
    return json.loads(p.stdout.splitlines()[-1])


def main(folder=HERE, sealed=SEALED):
    locked = load(folder / "plans.json")
    if digest(locked["plans"]) != locked["digest"] or (folder / "outcome.json").exists():
        raise SystemExit("Plans changed or already run")
    checker, eps = load(sealed / "checker.json"), {x["episode"]: x for x in load(folder / "episodes.json")}
    jobs, notes = {}, {}
    for n, p in locked["plans"].items():
        pair, alive = eps[n]["pair"], p["prior_state"]["alive"]
        spare = next(k for k in sorted(partial(pair)) if K.INVERSE_TYPE[k[0]] != k[1])
        def job(receipts):
            return dict(pair=pair, domains=eps[n]["domains"], receipts=receipts, forecasts={u: p["forecasts"][u] for u, _ in receipts}, unrelated=[*spare, RULES[spare]])
        first = [p["prior"], checker[p["prior"]]]
        jobs[n + ".none"] = job([first])
        for m, u in enumerate(p["menu"]):
            f = p["forecasts"][u]
            said = sorted({f[i][0] for i in alive} - {None, checker[u]})
            wide = sorted({a for a, _ in f} - {None, checker[u]})
            wrong = said[0] if said else wide[0] if wide else None
            jobs[f"{n}.q{m}"] = job([first, [u, checker[u]]])
            if wrong:
                jobs[f"{n}.q{m}x"] = job([first, [u, wrong]])
            notes[f"{n}.q{m}"] = dict(donor=u, reply=checker[u], corrupt=wrong, corrupt_kind="surviving" if said else "already eliminated" if wide else "missing alternative")
    save(folder / "jobs.json", jobs); save(folder / "replies.json", notes)
    base, copy = folder / "world", folder / "world-copy"
    base.mkdir()
    out = dict(start=step("start", folder), admit=step("admit", folder))
    save(folder / "states.json", dict(states=out["admit"], digest=digest(out["admit"])))      # every knowledge state is fixed before a target is opened
    out["reopen"] = step("admit", folder)
    rows = {(r := json.loads(l))["id"]: r for l in (folder / "panel.jsonl").read_text().splitlines()}
    items, asks = {i["id"]: i for i in load(folder / "items.json")}, {}
    for t in load(folder / "targets.json"):
        n, i = t["episode"], items[t["id"]]
        a = asks.setdefault(n, dict(pair=eps[n]["pair"], partial={"+".join(k): v for k, v in partial(eps[n]["pair"]).items()}, targets={}))
        a["targets"][t["id"]] = dict(edges=rows[t["id"]]["edges"], query=[i["people"].index(x) for x in i["question"]])
    save(folder / "asks.json", asks)
    out["ask"] = step("ask", folder)
    shutil.copytree(base, copy)
    out["remove"] = step("remove", folder, copy)
    out["ask_removed"] = step("ask", folder, copy)
    out["ask_restored"] = step("ask", folder)
    out["duplicate"], out["admit_duplicate"] = step("duplicate", folder), step("admit", folder)
    out["withdraw"], out["admit_withdrawn"] = step("withdraw", folder), step("admit", folder)
    out["ask_withdrawn"] = step("ask", folder)
    out["replay"], out["admit_replayed"] = step("replay", folder), step("admit", folder)
    save(folder / "outcome.json", dict(out, plan_digest=locked["digest"]))


if __name__ == "__main__":
    with ledger("store, restart and transfer"):
        main()
