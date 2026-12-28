"""Post hoc, exploratory, not frozen: arm TW = T's priority claims, then W's order in place of H's. Same lists, same simulated replies. python -B extra.py"""
from rescore import *


def play():
    S, F = panel(), load(HERE / "lists.json")
    checker, home = Checker(S), {u: i for i, s in S.items() for u in s.claims}
    judge = Judge(S, checker.gold, load(SEALED / "reindexed" / "future.json"))
    base = {i: judge.look(i, *s.state({})) for i, s in S.items()}
    locked, out = load(HERE / "locked.json")["logs"], {}
    order = {k: sorted(F["orders"][f"W/{k}"], key=lambda u: -F["tiers"][u]) for k in (4, 8)}
    for rate in RATES:
        reps = REPLICAS if rate else (0,)
        for r in reps:
            reply = checker.replies(rate, r)
            for k in (4, 8):
                log = []
                for n, u in enumerate(order[k][:BEST], 1):
                    v = reply(home[u], u, S[home[u]].groups[u], "A")
                    log.append(dict(story=home[u], uid=u, proposal=False, reply=v, applied=v, start=n, end=n))
                for arm, l in [("TW", log)] + [(a, locked[f"{a}|{rate}|{r}|{k}"]) for a in ("H", "W", "T", "S")]:
                    for q in QS[1:]:
                        rows = {i: judge.look(i, *S[i].state(x)) for i, x in final(S, l, q).items()}
                        for f in ("q1", "future", "wrong1", "pairs"):
                            c = out.setdefault(f"{arm}|{rate} Q{q} {k}", {})
                            c[f] = c.get(f, 0) + sum(rows.get(i, base[i])[f] for i in S if S[i].k == k) / len(reps)
    return {a: {f: round(v, 3) for f, v in x.items()} for a, x in out.items()}


if __name__ == "__main__":
    with ledger("post hoc arm TW"):
        out = play()
    save(HERE / "extra.json", out)
    for a in ("H", "W", "T", "TW", "S"):
        print(a, {f"{rate} Q{q}": {f: round(out[f"{a}|{rate} Q{q} 4"][f] + out[f"{a}|{rate} Q{q} 8"][f], 2) for f in ("q1", "future", "wrong1", "pairs")} for rate in RATES for q in QS[1:]})
