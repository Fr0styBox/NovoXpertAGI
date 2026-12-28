"""Repair of one bookkeeping defect found at scoring. save() sorts keys, so the hidden questions, stored as positions in the
generator's order of people, were read as positions in the sorted order. The same seed gives the same stories; the same drawn pairs are written again in
the stored order. No draw, answer, plan, reply or lock changes. python -B remap.py"""
from common13 import *
from make13 import SEED
import shutil


def main():
    items, future, checker = load(HERE / "items.json"), load(SEALED / "future.json"), load(SEALED / "checker.json")
    out, moved, bad_before, bad_after = {}, 0, 0, 0
    for k in (4, 8):
        g = old.direct_generator(G, K)(POOL, NAMES, RULES, random.Random(f"{SEED}/{k}"))
        for item in (i for i in items if i["k"] == k):
            row = None
            while not row:
                row = g.story(k, "x", 0, "distractors")
            sexes, _, ask = old.gold(row, K)
            if row["story"] != item["text"] or ask != item["question"] or sexes != item["genders"]:
                raise SystemExit("The generator did not repeat " + item["id"])
            drawn, stored, f = list(sexes), list(item["genders"]), future[item["id"]]
            q = [[stored.index(drawn[a]), stored.index(drawn[b])] for a, b in f["queries"]]
            graph = sorted((stored.index(a), stored.index(b), w) for a, w, b in checker[item["id"]])
            said = lambda pairs: [K.solve(graph, *p, RULES)["answer"] for p in pairs]
            bad_before += said(f["queries"]) != f["answers"][1:]
            bad_after += said(q) != f["answers"][1:]
            moved += q != f["queries"]
            out[item["id"]] = {**f, "queries": q}
    print(dict(stories=len(out), indices_moved=moved, true_graph_disagrees_before=bad_before, after=bad_after))
    if bad_after:
        raise SystemExit("Not explained by the order of names")
    to = SEALED / "reindexed"
    to.mkdir()
    save(to / "future.json", out)
    shutil.copy(SEALED / "checker.json", to / "checker.json")


if __name__ == "__main__":
    with ledger("repair of the hidden question indices"):
        main()
