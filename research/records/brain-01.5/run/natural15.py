"""600 fresh stories of 8 relations for the clash study. No feasibility choice, no case dropped after reading. python -B natural15.py make|read [seconds]"""
from make15 import *

N, K_ = 600, 8


def make(folder, sealed, n, seed, seconds=120):
    if (folder / "items.json").exists():
        raise SystemExit("Already made")
    rng, began, picked, seen = random.Random(f"{seed}/natural"), time.time(), [], set()
    while len(picked) < n and time.time() - began < seconds:
        people = G.build_family(rng, generations=rng.choice((4, 5)))
        graph = G.stated_graph(people)
        for _ in range(25):
            path = [rng.randrange(len(people))]
            while len(path) <= K_ and (free := [o for o, _ in graph[path[-1]] if o not in path]):
                path.append(rng.choice(free))
            if len(path) <= K_ or (target := G.relation(people[path[0]], people[path[-1]])) is None:
                continue
            edges = chain_edges(people, path)
            words = tuple(e[2] for e in edges[:K_])
            if words not in seen and solve(edges, (0, K_), RULES)["answer"] == target:          # the study's own acceptance rule
                seen.add(words)
                picked.append(dict(people=people, path=path, words=words, k=K_, edges=edges, target=target))
                break
    used = old.used_wordings()
    for f in ("<WORK>/brain012/run/items.json", "<WORK>/brain013/run/items.json", "<WORK>/brain014/run/items.json", HERE / "items.json"):
        used |= {old.masked(r["text"]) for r in load(f)} if Path(f).exists() else set()
    gen, items, gold = G.Generator(POOL, NAMES, RULES, random.Random(f"{seed}/natural words")), [], {}
    for m, it in enumerate(picked):
        text, edges = write(gen, used, it)
        uid = tie("natural", seed, m)[:12]
        items.append(dict(id=uid, **text))
        gold[uid] = dict(answer=it["target"], edges=edges, words=list(it["words"]))
    items.sort(key=lambda x: x["id"])
    folder.mkdir(exist_ok=True); sealed.mkdir(exist_ok=True)
    save(folder / "items.json", items); save(sealed / "gold.json", gold)
    print("stories", len(items), "seconds", round(time.time() - began, 1))


if __name__ == "__main__":
    if sys.argv[1] == "make":
        with ledger("make the natural clash stories"):
            make(HERE / "natural", SEALED / "natural", N, SEED)
    else:
        import read15
        with ledger("read the natural clash stories"):
            read15.main(int(sys.argv[2]) if len(sys.argv) > 2 else 400, HERE / "natural")
