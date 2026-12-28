"""Recompute the whole decision chain of Brain 01.7 from the aliased read links and compare it with the shipped results.
    python replay.py            fixtures, lock, scores, metrics, checks (about 1 minute)
    python replay.py --no-fixtures   without the 28 store fixtures
    python replay.py --store    also the real store: learn, challenge, restart, withdraw, late copy, rebuild (2 to 3 minutes more)
Python 3.10+, standard library only. No network, no model. Works in a temporary folder and changes nothing here."""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
ENV = dict(os.environ, B17_DATA=str(DATA), PYTHONDONTWRITEBYTECODE="1")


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
        return {k: sorted((norm(i) for i in v), key=lambda i: json.dumps(i, sort_keys=True)) if k in ("attempts", "kinds", "branches") else norm(v) for k, v in x.items() if k not in ("selector_input", "untouched")}
    return [norm(i) for i in x] if isinstance(x, list) else x


def rows(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def main():
    tmp = Path(tempfile.mkdtemp(prefix="brain017-replay-"))
    work, sealed, result = tmp / "run", DATA / "evaluator", {}
    work.mkdir()
    try:
        for f in ("items.json", "panel.jsonl", "registry.json", "episodes.json", "siblings.json"):
            shutil.copy(DATA / f, work / f)
        if "--no-fixtures" not in sys.argv:
            print("fixtures on the store"); p = run("test17.py"); result["fixtures"] = p.stderr.strip().splitlines()[-1] == "OK"
        print("choices, scores, metrics, checks")
        run("study17.py", "lock", work, sealed)
        result["locked choices"] = norm(json.loads((work / "locked.json").read_text())["episodes"]) == norm(json.loads((DATA / "locked.json").read_text())["episodes"])
        shutil.copy(DATA / "locked.json", work / "locked.json")        # same content, kept so that row order is the shipped one
        run("study17.py", "score", work, sealed)
        key = lambda r: json.dumps(norm(r), sort_keys=True)
        result["sibling answers"] = sorted(map(key, rows(work / "tables.jsonl"))) == sorted(map(key, rows(DATA / "tables.jsonl")))
        result["played arms"] = sorted(map(key, rows(work / "runs.jsonl"))) == sorted(map(key, rows(DATA / "runs.jsonl")))
        run("metrics17.py", work, sealed)
        a, b = (json.loads((d / "metrics.json").read_text()) for d in (work, DATA))
        for m in (a, b):
            m["causal_changed_rule_transfers"]["rows"].sort(key=json.dumps)
        result["metrics"] = a == b
        run("check17.py", work, sealed)
        result["checks"] = json.loads((work / "checks.json").read_text())["ok"]
        if "--store" in sys.argv:
            print("store"); run("run17.py", work)
            c = json.loads((work / "store-checks.json").read_text())
            result["store equals memory"] = not any(c["different"].values()) and c["teacher_attempts"] == 0 and c["rebuild_same"][0] == c["rebuild_same"][1]
            o, s = (json.loads((d / "outcome.json").read_text()) for d in (work, DATA))
            result["store answers"] = all(o[k][n][x] == s[k][n][x] for k in s if k.startswith("ask") for n in s[k] for x in ("experimental", "committed", "rules"))
        print(json.dumps(result, indent=1))
        print("ALL EQUAL" if all(result.values()) else "DIFFERENCES FOUND")
        return 0 if all(result.values()) else 1
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
