"""Arm D's prior: false claims in the disclosed 01.1 donor history, by alert bucket and priority (tier above 0) under the new view. python -B prior13.py"""
from common13 import *
from collections import Counter


def main():
    items, labels = {i["id"]: i for i in load("<WORK>/brain01/run/fg-items.json")["donor"]}, load("<WORK>/brain01/sealed/fg-labels-donor.json")
    n, bad = Counter(), Counter()
    for l in open("<WORK>/brain012/run/history.jsonl"):
        r = json.loads(l)
        s = Story(items[r["id"]], r["edges"], r["margins"])
        gold = {(s.names.index(a), s.names.index(b), w) for a, w, b in labels[r["id"]]["edges"]}
        for u, (t, _) in s.ranks({})[0].items():
            cell = f"{bucket(s.claims[u])}/{int(t > 0)}"
            n[cell] += 1
            bad[cell] += not s.groups[u] <= gold
    cells = [f"{b}/{p}" for b in range(4) for p in (0, 1)]
    return dict(claims={c: n[c] for c in cells}, false={c: bad[c] for c in cells}, rate={c: (bad[c] + 0.5) / (n[c] + 1) for c in cells})


if __name__ == "__main__":
    with ledger("arm D's prior from the donor history"):
        out = main()
        save(HERE / "prior.json", out)
        print(out)
