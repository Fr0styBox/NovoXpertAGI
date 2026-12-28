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


def norm(x, digits=9):
    """Lists whose order followed the private words are compared as sets."""
    if isinstance(x, dict):
        return {k: sorted((norm(i, digits) for i in v), key=lambda i: json.dumps(norm(i), sort_keys=True)) if k in ("flow", "terms", "branches", "kinds", "rules", "options", "candidates") and isinstance(v, list) else norm(v, digits) for k, v in x.items()}
    return [norm(i, digits) for i in x] if isinstance(x, list) else round(x, digits) if isinstance(x, float) else x


SIGNS = ("up", "down", "zero")


def signs_fit(d):
    """The three sign counts of a contrast must follow from its own values per pair."""
    v = list(d["by_pair"].values())
    return [d.get(k) for k in SIGNS] == [sum(x > 0 for x in v), sum(x < 0 for x in v), sum(x == 0 for x in v)]


def same(a, b, sums=False):
    """Equal structure and words. Numbers may differ by at most 2e-9, because sums run in another order under aliases.
    Two consequences of that order are handled openly:
    - Sums printed with six decimals (under "arms" and "counts") may differ by one unit of the last printed decimal, when the exact sum lies on a rounding border.
    - Probabilities are stored with twelve decimals, so a pair whose difference is zero can show as -1e-12 and be counted as "down". The values per pair are
      compared as numbers, and the counts up, down and zero are checked against the values of their own file instead of against each other."""
    if isinstance(a, dict):
        if not isinstance(b, dict) or a.keys() != b.keys():
            return False
        signed = "by_pair" in a and "up" in a
        if signed and not (signs_fit(a) and signs_fit(b)):
            return False
        return all(same(a[k], b[k], (sums or k in ("arms", "counts")) and k != "utility") for k in a if not (signed and k in SIGNS))
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(same(x, y, sums) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b)):
            return False
        return abs(a - b) <= 2e-9 or (sums and abs(a - b) <= 1.001e-6 and all(round(x, 6) == x for x in (a, b)))
    return a == b


raw = lambda x: norm(x, 15)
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
        result["metrics"] = all(same(raw(a[r]), raw(b[r])) for r in routes)
        result["decision"] = same(raw(load(work / "decision.json")), raw(load(DATA / "decision.json")))
        go(["safety19.py", work, sealed]); result["safety arms"] = same(raw(load(work / "safety.json")), raw(load(DATA / "safety.json"))) and rows("recheck.jsonl")
        go(*[["explore19.py", work, sealed, k, N] for k in range(N)]); go(["explore19.py", work, sealed, "join", N])
        result["planned pair"] = same(raw(load(work / "explore.json")), raw(load(DATA / "explore.json")))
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
