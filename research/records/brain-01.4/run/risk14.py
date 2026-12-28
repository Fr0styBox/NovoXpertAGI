"""History for the optional risk discount: how often a fully scored 01.3 story has a wrong link in its proof, by alert. python -B risk14.py"""
from common14 import *


def main():
    sys.path.append("<WORK>/brain012/run")
    import common12 as c12                                        # only for its alert rule
    R = "<WORK>/brain013/"
    rows = [json.loads(l) for l in open(R + "run/panel.jsonl")]
    items, gold, proof = {i["id"]: i for i in load(R + "run/items.json")}, load(R + "sealed/checker.json"), load(R + "run/lists.json")["proof"]
    n = {"plain": [0, 0], "alert": [0, 0]}
    for r in rows:
        s = c12.Story(items[r["id"]], r["edges"], r["margins"])
        true = {(s.names.index(a), s.names.index(b), w) for a, w, b in gold[r["id"]]}
        kind = "alert" if any(c.inverse_alert or c.no_text_support for c in s.claims.values()) else "plain"
        n[kind][1] += 1
        n[kind][0] += any(proof.get(u) and not g <= true for u, g in s.groups.items())
    return dict(counts=n, risk={k: bucket_risk(*v) for k, v in n.items()}, source="400 stories of 01.3, all links checked against the family records, disjoint from this panel")


if __name__ == "__main__":
    with ledger("risk history"):
        out = main()
        save(HERE / "risk.json", out)
        print(out)
