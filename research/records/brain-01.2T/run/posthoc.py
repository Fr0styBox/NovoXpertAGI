"""Post hoc control, found by the recount: without an answer, fill every empty inverse slot at no question. Not frozen, exploratory."""
from score12 import *


def main():
    logs, labels, ev = load(HERE / "asked.json"), load(SEALED / "labels.json"), panel()
    base = {s.id: s for s, _, _ in ev}; after = {a.id: a for _, a, _ in ev}
    truth = {i: Truth(s, labels[i]) for i, s in base.items()}
    def fill(s, g):
        if s.solve(g)["answer"] is not None:
            return g
        have = {e[:2] for e in g}
        return frozenset(g | {s.inverse(e) for e in g if (e[1], e[0]) not in have})
    res, out = {}, {}
    for arm in ("C", "B", "H", "A", "T", "S", "P"):
        for q in ((0,) if arm == "C" else (10, 25, 50)):
            pool = after if arm == "A" else base
            rep = {i: {} for i in base}
            for k in (4, 8):
                for x in (logs[f"{arm}/{k}"][:q] if arm != "C" else []):
                    rep[x["story"]][frozenset(map(tuple, x["group"]))] = x["reply"]
            for f in (0, 1):
                rows = {i: look(s, truth[i], (fill(s, s.apply(rep[i])) if f else s.apply(rep[i]))) for i, s in pool.items()}
                res[arm, q, f] = rows
                t = total(rows.values()); out[f"{arm} Q{q}{' + fill' if f else ''}"] = {x: t[x] for x in ("correct", "wrong", "open", "wrong_pairs", "false")}
    pairs = {f"{a} - {b}": versus(res[a_], res[b_]) for a, b, a_, b_ in (
        ("T50", "H50+fill", ("T", 50, 0), ("H", 50, 1)), ("T25", "H25+fill", ("T", 25, 0), ("H", 25, 1)), ("T50+fill", "H50+fill", ("T", 50, 1), ("H", 50, 1)), ("T25+fill", "H25+fill", ("T", 25, 1), ("H", 25, 1)), ("T10+fill", "H10+fill", ("T", 10, 1), ("H", 10, 1)),
        ("P50+fill", "H50+fill", ("P", 50, 1), ("H", 50, 1)), ("C+fill", "C", ("C", 0, 1), ("C", 0, 0)))}
    save(HERE / "posthoc.json", dict(arms=out, pairs=pairs))
    for a, x in out.items(): print(a, x)
    for a, x in pairs.items(): print(a, x)


if __name__ == "__main__":
    with ledger("post hoc inverse-fill control"):
        main()
