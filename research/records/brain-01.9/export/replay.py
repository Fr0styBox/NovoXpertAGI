"""Recompute the decision chain of Brain 01.9 from the aliased readings and compare it with the shipped results.
    python replay.py            fixtures, locks of all four routes, tables, scores, metrics, decision, safety arms, planned pair, proofs, checks
    python replay.py --main     the same for the primary route only
    python replay.py --store    also the real store: learn, challenge, restart, withdraw, copies, rebuild, return, one guarded process per job and stage
    python replay.py --parts 4  how many processes side by side (default 4)
Python 3.10+, standard library only, no network, no model. Works in a temporary folder and changes nothing here. No time limit."""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
ENV = dict(os.environ, B19_DATA=str(DATA), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
N = int(sys.argv[sys.argv.index("--parts") + 1]) if "--parts" in sys.argv else 4


def go(*jobs):
    """Runs commands side by side; stops at the first failure."""
    t = time.time()
    P = [subprocess.Popen([sys.executable, "-B", *map(str, a)], cwd=HERE, env=ENV, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for a in jobs]
    out = [p.communicate() for p in P]
    print("  " + " ".join(Path(str(x)).name for x in jobs[0]), f"x{len(jobs)}" if len(jobs) > 1 else "", f"{time.time() - t:.0f} s", flush=True)
    for p, (o, e) in zip(P, out):
        if p.returncode:
            print(o[-1500:], e[-3000:])
            raise SystemExit("stopped")
    return [o for o, _ in out], [e for _, e in out]


def norm(x):
    """Lists whose order followed the private words are compared as sets."""
    if isinstance(x, dict):
        return {k: sorted((norm(i) for i in v), key=lambda i: json.dumps(i, sort_keys=True)) if k in ("flow", "terms", "branches", "kinds", "rules", "options", "candidates") and isinstance(v, list) else norm(v) for k, v in x.items()}
    return [norm(i) for i in x] if isinstance(x, list) else round(x, 9) if isinstance(x, float) else x


def same(a, b):
    """Equal structure and words; numbers may differ by at most 2e-9, because sums run in another order under aliases."""
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(map(same, a, b))
    if isinstance(a, float) or isinstance(b, float):
        return all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b)) and abs(a - b) <= 2e-9
    return a == b


load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
line = lambda p: [json.dumps(norm(json.loads(l)), sort_keys=True) for l in open(p, encoding="utf-8")]


def main():
    tmp = Path(tempfile.mkdtemp(prefix="brain019-replay-"))
    work, sealed, result = tmp / "run", DATA / "evaluator", {}
    work.mkdir()
    routes = [p.name[7:-5] for p in sorted(DATA.glob("locked-*.json"))]
    routes = ["21101-B"] if "--main" in sys.argv else sorted(routes, key=lambda r: (r != "21101-B", r))
    readers = sorted({r.split("-")[0] for r in routes} | {"23509"})
    rows = lambda pattern: sorted(x for p in work.glob(pattern) for x in line(p)) == sorted(x for p in DATA.glob(pattern) for x in line(p))
    try:
        for f in ("items.json", "registry.json", "episodes.json", "siblings.json", *(f"panel-{r}.jsonl" for r in readers)):
            shutil.copy(DATA / f, work / f)
        _, e = go(["test19.py"]); result["fixtures"] = "OK" in e[0].splitlines()[-1]
        for r in routes:
            go(*[["lock19.py", "part", work, r, k, 2 * N] for k in range(2 * N)])
            go(["lock19.py", "join", work, r, 2 * N])
            a, b = load(work / f"locked-{r}.json"), load(DATA / f"locked-{r}.json")
            result[f"locked trees {r}"] = norm(a["episodes"]) == norm(b["episodes"])
        for r in readers:
            go(*[["score19.py", "tables", work, r, k, N] for k in range(N)])
            result[f"sibling answers {r}"] = rows(f"tables-{r}.*.jsonl")
        for r in routes:
            go(*[["score19.py", "score", work, sealed, r, k, N] for k in range(N)])
            result[f"histories {r}"] = rows(f"histories-{r}.*.jsonl")
        go(["metrics19.py", work, sealed, ",".join(routes)])
        a, b = load(work / "metrics.json"), load(DATA / "metrics.json")
        result["metrics"] = all(same(norm(a[r]), norm(b[r])) for r in routes)
        result["decision"] = same(norm(load(work / "decision.json")), norm(load(DATA / "decision.json")))
        go(["safety19.py", work, sealed]); result["safety arms"] = same(norm(load(work / "safety.json")), norm(load(DATA / "safety.json"))) and rows("recheck.jsonl")
        go(*[["explore19.py", work, sealed, k, N] for k in range(N)]); go(["explore19.py", work, sealed, "join", N])
        result["planned pair"] = same(norm(load(work / "explore.json")), norm(load(DATA / "explore.json")))
        go(*[["proofs19.py", work, sealed, k, N] for k in range(N)]); result["proofs"] = rows("proofs.*.jsonl")
        go(["check19.py", "numbers", work, sealed], ["check19.py", "solver", work, sealed])
        c = load(work / "check-numbers.json")
        result["same choices after renumbering"] = not c["flows different"] and not c["histories different"]
        result["second solver under other names"] = not any(load(work / "check-solver.json")["different"].values())
        if "--store" in sys.argv:
            go(["run19.py", work, sealed])
            a, b = load(work / "store-checks.json"), load(DATA / "store-checks.json")
            result["store equals memory"], result["asking was guarded"] = a["store_ok"], a["guard_ok"]
            result["store checks"] = all(norm(a[k]) == norm(b[k]) for k in b if k not in ("seconds", "total", "gains")) and norm({"options": a["gains"]}) == norm({"options": b["gains"]})
        print(json.dumps(result, indent=1))
        print("ALL EQUAL" if all(result.values()) else "DIFFERENCES FOUND")
        return 0 if all(result.values()) else 1
    finally:
        if "--keep" in sys.argv:
            print("kept")
        else:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
