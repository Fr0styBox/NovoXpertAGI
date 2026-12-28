"""Stories for arms F and G. No reader, no torch. Restartable: python -B prepare_fg.py --part N of 4 parts, then join.

Each part has its own random stream, so the parts can be made at the same time and the result does not depend on the order.
"""
import argparse
from common import *

SIZES = dict(donor=300, calibration=100, scored=900)
SEED, PARTS = 73210001, 4


def part(n):
    K, G, rules, pool, names = resources()
    out = {}
    for split, size in SIZES.items():
        for k in (4, 8):
            rng = random.Random(f"{SEED}/{split}/{k}/{n}")
            g, want, rows = direct_generator(G, K)(pool, names, rules, rng), size // 2 // PARTS + (n < size // 2 % PARTS), []
            while len(rows) < want:
                row = g.story(k, "x", 0, "distractors")
                if row:
                    genders, edges, ask = gold(row, K)
                    rows.append(dict(text=row["story"], genders=genders, question=ask, k=k, edges=edges, target=row["target_text"]))
            out[f"{split}/{k}"] = rows
    save(SEALED / f"fg-part{n}.json", out)
    print("part", n, {k: len(v) for k, v in out.items()})


def join():
    parts, used, seen, items, labels = [load(SEALED / f"fg-part{n}.json") for n in range(PARTS)], used_wordings(), set(), {}, {}
    clash = 0
    for split in SIZES:
        rows = [r for i in range(10 ** 4) for k in (4, 8) for p in parts for r in p[f"{split}/{k}"][i:i + 1]]
        for i, r in enumerate(rows):
            w, ident = masked(r["text"]), f"fg-{split[0]}{i:04d}"
            clash += w in used or w in seen
            seen.add(w)
            items.setdefault(split, []).append(dict(id=ident, text=r["text"], genders=r["genders"], question=r["question"], k=r["k"]))
            labels[ident] = dict(edges=r["edges"], target=r["target"])
    if clash:
        raise SystemExit(f"{clash} stories repeat a wording")
    save(RUN / "fg-items.json", items)
    save(SEALED / "fg-labels.json", labels)
    print({s: len(v) for s, v in items.items()}, "items", sha(RUN / "fg-items.json")[:12], "labels", sha(SEALED / "fg-labels.json")[:12])


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--part", type=int)
    n = a.parse_args().part
    join() if n is None else part(n)
