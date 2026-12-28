"""Recompute the whole decision chain of Brain 01.8 from the aliased read links and compare it with the shipped results.
    python replay.py            fixtures, lock, scores, metrics, checks (about 1 minute)
    python replay.py --no-fixtures   without the 32 fixtures
    python replay.py --store    also the real store: learn, challenge, restart, withdraw, late copy, rebuild (2 to 3 minutes more)
Python 3.10+, standard library only. No network, no model. Works in a temporary folder and changes nothing here."""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
ENV = dict(os.environ, B18_DATA=str(DATA), PYTHONDONTWRITEBYTECODE="1")


def run(*a):
    t = time.time()
    p = subprocess.run([sys.executable, "-B", *map(str, a)], cwd=HERE, env=ENV, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    print(f"  {a[0]} {a[1] if len(a) > 1 and len(str(a[1])) < 9 else ''} exit {p.returncode}, {time.time() - t:.0f} s", flush=True)
    if p.returncode:
        print(p.stdout[-1500:], p.stderr[-3000:])
        raise SystemExit("stopped")
    return p


def norm(x):
    """Everything must be equal as it stands, with three exceptions. The order inside attempts, kinds and branches followed the private words, so these are compared as sets.
    selector_input is a digest over the private words. untouched notes whether this particular solver ever looked a key up, which depends on its search order."""
    if isinstance(x, dict):
        return {k: sorted((norm(i) for i in v), key=lambda i: json.dumps(i, sort_keys=True)) if k in ("attempts", "kinds", "branches", "R safe", "V safe") else norm(v) for k, v in x.items() if k not in ("selector_input", "untouched")}
    return [norm(i) for i in x] if isinstance(x, list) else x


def rows(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def main():
    tmp = Path(tempfile.mkdtemp(prefix="brain018-replay-"))
    work, sealed, result = tmp / "run", DATA / "evaluator", {}
    work.mkdir()
    try:
        for f in ("items.json", "panel.jsonl", "registry.json", "episodes.json", "siblings.json"):
            shutil.copy(DATA / f, work / f)
        if "--no-fixtures" not in sys.argv:
            print("fixtures on the store"); p = run("test18.py"); result["fixtures"] = p.stderr.strip().splitlines()[-1] == "OK"
        print("choices, scores, metrics, checks")
        run("study18.py", "lock", work, sealed)
        part = lambda f: {k: norm(json.loads((f / "locked.json").read_text())[k]) for k in ("episodes", "stress")}
        result["locked choices and stress search"] = part(work) == part(DATA)
        shutil.copy(DATA / "locked.json", work / "locked.json")        # same content, kept so that row order is the shipped one
        run("study18.py", "score", work, sealed)
        key = lambda r: json.dumps(norm(r), sort_keys=True)
        for name, f in (("sibling answers, ten readouts", "tables.jsonl"), ("played arms", "runs.jsonl"), ("wrong checkers", "histories.jsonl")):
            result[name] = sorted(map(key, rows(work / f))) == sorted(map(key, rows(DATA / f)))
        both = lambda f: [json.loads((d / f).read_text()) for d in (work, DATA)]
        run("metrics18.py", work, sealed); a, b = both("metrics.json"); result["metrics"] = a == b
        run("point18.py", work, sealed); a, b = both("pointer.json"); a.pop("seconds"), b.pop("seconds"); result["disagreement as a pointer"] = a == b
        run("check18.py", work, sealed)
        result["checks"] = json.loads((work / "checks.json").read_text())["ok"]
        if "--store" in sys.argv:
            print("store"); run("run18.py", work)
            c = json.loads((work / "store-checks.json").read_text())
            g = c["guard"]
            result["store equals memory"] = not any(c["different"].values()) and not c["unmatched_workers"] and c["rebuild_same"][0] == c["rebuild_same"][1]
            result["asking process was guarded"] = g["probes_refused"][0] == g["probes_refused"][1] and not g["attempts_while_answering"] and not g["full_table_present"]
            o, s = both("outcome.json")
            result["store answers"] = all(o[k]["jobs"][n][x] == s[k]["jobs"][n][x] for k in s if k.startswith("ask") for n in s[k]["jobs"] for x in ("experimental", "committed", "rules"))
            run("final18.py", work, sealed); a, b = both("decision.json"); result["decision"] = a == b
        print(json.dumps(result, indent=1))
        print("ALL EQUAL" if all(result.values()) else "DIFFERENCES FOUND")
        return 0 if all(result.values()) else 1
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
