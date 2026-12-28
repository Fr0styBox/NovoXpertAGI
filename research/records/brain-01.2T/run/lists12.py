"""Fixed question lists of A, B, M, Random, H, L and T. Opens the history's verdicts, never the panel's labels. python -B lists12.py"""
from common12 import *
ARMS = ("A", "B", "M", "Random", "H", "L", "T")


def panel():
    rows = {(r := json.loads(l))["id"]: r for l in (HERE / "panel.jsonl").read_text().splitlines()}
    items = load(HERE / "items.json")
    if set(rows) != {i["id"] for i in items}:
        raise SystemExit("The reading is incomplete")
    return [(Story(i, rows[i["id"]]["edges"], rows[i["id"]]["margins"], rows[i["id"]]["logits"]),
             Story(i, rows[i["id"]]["A"]["edges"], rows[i["id"]]["A"]["margins"]), rows[i["id"]]) for i in items]


def history():
    items, labels = {i["id"]: i for i in load("<WORK>/brain01/run/fg-items.json")["donor"]}, load("<WORK>/brain01/sealed/fg-labels-donor.json")
    out = []
    for l in (HERE / "history.jsonl").read_text().splitlines():
        r = json.loads(l)
        s = Story(items[r["id"]], r["edges"], r["margins"])
        gold = {(s.names.index(a), s.names.index(b), w) for a, w, b in labels[r["id"]]["edges"]}
        out += [(c, not s.groups[u] <= gold) for u, c in s.claims.items()]
    return out


def main():
    past = history()
    rates, everything = learn(past), panel()
    out = dict(rates=rates, history=dict(claims=len(past), false=sum(y for _, y in past), per_bucket=[[sum(bucket(c) == i for c, _ in past), sum(y for c, y in past if bucket(c) == i)] for i in range(4)]),
               lists={}, tiers={}, trace=dict(stories=0, equal_to_solver=0, mismatches=[], equal_to_reader=0), seconds={})
    for k in (4, 8):
        rows = [x for x in everything if x[0].k == k]
        t0 = time.time()
        for s, _, r in rows:
            out["trace"]["stories"] += 1
            try:
                t, out["tiers"][s.id] = s.tiers(s.C)
                out["trace"]["equal_to_solver"] += 1
                out["trace"]["equal_to_reader"] += [t.outcome["answer"], t.outcome["status"]] == r["status"]
            except ValueError as error:
                out["trace"]["mismatches"].append([s.id, str(error)])
                out["tiers"][s.id] = dict.fromkeys(s.claims, 0)
        out["seconds"][f"trace {k}"] = round(time.time() - t0, 2)
        base, after = [c for s, _, _ in rows for c in s.claims.values()], [c for _, a, _ in rows for c in a.claims.values()]
        tiers = {u: t for s, _, _ in rows for u, t in out["tiers"][s.id].items()}
        for arm in ARMS:
            out["lists"][f"{arm}/{k}"] = list(plan_trace(base, tiers, max(QS)) if arm == "T" else plan(after if arm == "A" else base, arm, max(QS), rates=rates))
    out["digest"] = digest(out["lists"])
    return out


if __name__ == "__main__":
    with ledger("trace and fixed lists"):
        out = main()
        if (HERE / "lists.json").exists():
            print("again, same digest:", load(HERE / "lists.json")["digest"] == out["digest"])
        else:
            save(HERE / "lists.json", out)
        print({k: out[k] for k in ("rates", "history", "trace", "seconds", "digest")})
