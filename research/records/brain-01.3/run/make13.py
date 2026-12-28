"""Evaluator: 400 new stories, their checker file and their hidden questions. No reader, no torch. python -B make13.py"""
from common13 import *
from collections import Counter, deque
SEED = 74200001


def spread(edges, start):
    near, q = {start: 0}, deque([start])
    while q:
        a = q.popleft()
        for x, y, _ in edges:
            if x == a and y not in near:
                near[y] = near[a] + 1
                q.append(y)
    return near


def hidden(i, names, edges, ask):
    """Two label-independent draws: (ordered pair, answer, length), or None."""
    graph = sorted((names.index(a), names.index(b), w) for a, w, b in edges)
    stated, first = {frozenset(e[:2]) for e in graph}, tuple(names.index(n) for n in ask)
    far = {a: spread(graph, a) for a in range(len(names))}
    pool = [(a, b) for a in far for b in far[a] if a != b and far[a][b] >= 2 and frozenset((a, b)) not in stated | {frozenset(first)}]
    pool.sort(key=lambda p: digest([SEED, i, list(p)]))
    solve = lambda p: K.solve(graph, *p, RULES)["answer"]
    got = []
    for p in pool:
        if (w := solve(p)) is not None:
            got.append((p, w, far[p[0]][p[1]]))
            break
    if not got:
        return None
    rest = [p for p in pool if frozenset(p) != frozenset(got[0][0])]
    for p in sorted(rest, key=lambda p: far[p[0]][p[1]] == got[0][2]):          # another length first, the draw's order inside
        if (w := solve(p)) is not None:
            got.append((p, w, far[p[0]][p[1]]))
            return solve(first), far[first[0]].get(first[1]), got
    return None


def main(per=200, folder=HERE, sealed=SEALED, seed=SEED):
    if (folder / "items.json").exists():
        raise SystemExit("Already made")
    used, R = old.used_wordings(), "<WORK>/brain01/run/"
    used |= {old.masked(r["text"]) for n in (0, 1) for r in load(R + f"dev-part{n}.json")} | {old.masked(r["text"]) for rs in load(R + "fg-items.json").values() for r in rs}
    used |= {old.masked(r["text"]) for f in (R + "e-items.json", "<WORK>/brain01/rehearsal/run/e-items.json", "<WORK>/brain012/run/items.json") for r in load(f)}
    items, checker, future, out = [], {}, {}, Counter()
    for k in (4, 8):
        g, n = old.direct_generator(G, K)(POOL, NAMES, RULES, random.Random(f"{seed}/{k}")), 0
        while n < per:
            row = g.story(k, "x", 0, "distractors")
            if not row:
                continue
            if (w := old.masked(row["story"])) in used:
                out[f"{k} wording used before"] += 1
                continue
            sexes, edges, ask = old.gold(row, K)
            i, names = f"u{k}-{n:03d}", list(sexes)
            found = hidden(i, names, edges, ask)
            if found is None:
                out[f"{k} without two hidden questions"] += 1
                continue
            if found[0] != row["target_text"]:
                out[f"{k} reference solver differs from the generator"] += 1
                continue
            used.add(w)
            items.append(dict(id=i, k=k, text=row["story"], genders=sexes, question=ask))
            checker[i] = edges
            future[i] = dict(answers=[found[0]] + [x[1] for x in found[2]], queries=[list(x[0]) for x in found[2]], lengths=[found[1]] + [x[2] for x in found[2]])
            n += 1
    save(folder / "items.json", items); save(sealed / "checker.json", checker); save(sealed / "future.json", future)
    out["masked wordings"] = len({old.masked(r["text"]) for r in items})
    save(folder / "made.json", dict(excluded=dict(out), lengths={k: Counter(str(f["lengths"]) for i, f in future.items() if i[1] == str(k)).most_common(40) for k in (4, 8)}))
    print(len(items), "stories; excluded", dict(out))


if __name__ == "__main__":
    with ledger("make stories and hidden questions"):
        main()
