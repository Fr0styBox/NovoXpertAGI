"""The 400 new stories. No reader, no torch. python -B make.py"""
from common12 import *
SEED = 74100001


def main():
    if (HERE / "items.json").exists():
        raise SystemExit("Already made")
    used = old.used_wordings()
    R = "<WORK>/brain01/run/"
    used |= {old.masked(r["text"]) for n in (0, 1) for r in load(R + f"dev-part{n}.json")} | {old.masked(r["text"]) for rs in load(R + "fg-items.json").values() for r in rs}
    used |= {old.masked(r["text"]) for f in (R + "e-items.json", "<WORK>/brain01/rehearsal/run/e-items.json") for r in load(f)}
    items, labels, skipped = [], {}, 0
    for k in (4, 8):
        g, n = old.direct_generator(G, K)(POOL, NAMES, RULES, random.Random(f"{SEED}/{k}")), 0
        while n < 200:
            row = g.story(k, "x", 0, "distractors")
            if not row:
                continue
            if (w := old.masked(row["story"])) in used:
                skipped += 1
                continue
            used.add(w)
            sexes, edges, ask = old.gold(row, K)
            i = f"t{k}-{n:03d}"
            items.append(dict(id=i, k=k, text=row["story"], genders=sexes, question=ask))
            labels[i] = dict(edges=edges, target=row["target_text"])
            n += 1
    save(HERE / "items.json", items)
    save(SEALED / "labels.json", labels)
    print(len(items), "stories, skipped as already used:", skipped)


if __name__ == "__main__":
    with ledger("make stories"):
        main()
