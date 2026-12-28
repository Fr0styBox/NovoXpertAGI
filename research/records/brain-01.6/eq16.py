import sys; sys.path[:0] = ["<WORK>/brain016/run"]
import make16 as a, make16r as b, pickle
from common16 import *
with ledger("make the panel: old and new search compared"):
    pool, rich = pickle.load(open(BASE / "pools.pkl", "rb")); part = rich[:70]; n = same = 0; b0 = time.time()
    for pair in [(10, 3), (3, 10), (4, 8), (0, 5), (7, 2), (1, 6)]:
        d = tuple(a.domain(s, pool) for s in pair); w = tuple(RULES[SLOTS[s][0]] for s in pair)
        t = time.time(); x = a.exposed(pair, d, w, part); t1 = time.time(); y = b.exposed(pair, d, w, part); t2 = time.time()
        print(pair, x == y, len(x), round(t1 - t, 2), round(t2 - t1, 2))
        if time.time() - b0 > 25: break
    print("true table answers all:", all(solve(r["edges"], (0, r["k"]), RULES)["answer"] == r["target"] for r in part))
