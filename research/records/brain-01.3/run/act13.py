"""Every arm under every checker, then one lock. Opens checker.json through Checker only; never future.json. python -B act13.py [clean|0.05|0.1|control]"""
from lists13 import *
from pilot_tools import simulated_reply
BEST, RATES, REPLICAS = max(QS), (0, 0.05, 0.1), range(10)
STATIC, LOOPS = ("H", "W", "T", "Mix", "T2", "D"), ("S", "P")
PRIOR = load("<WORK>/brain013/run/prior.json")["rate"]                      # false claims in the 01.1 donor history, by alerts and priority


class Checker:
    """Evaluator side. A caller gets one bit per story, claim and checker."""
    def __init__(self, S, folder=SEALED):
        self.gold = {i: frozenset((S[i].names.index(a), S[i].names.index(b), w) for a, w, b in e) for i, e in load(folder / "checker.json").items()}

    def replies(self, rate, replica, shared=False):
        def reply(i, uid, group, checker):
            return simulated_reply(group <= self.gold[i], story=i, claim=uid, replica=replica, checker=checker, rate=rate, shared=shared)
        return reply


def surprising(claim, tier, reply):
    """Arm D: more likely the opposite, given the donor history of claims with these alerts and this priority, and an assumed error of 5 %."""
    false = PRIOR[f"{bucket(claim)}/{int(tier > 0)}"]
    yes, no = false * ASSUMED, false * (1 - ASSUMED)                       # P(false and YES), P(false and NO)
    t_yes, t_no = (1 - false) * (1 - ASSUMED), (1 - false) * ASSUMED
    return yes > t_yes if reply else no < t_no


def static(S, home, F, k, arm, reply, known_shared=False, limit=BEST):
    h, t = F["orders"][f"H/{k}"], F["orders"][f"{'W' if arm == 'W' else 'T'}/{k}"]
    log, used, spent, state = [], set(), 0, {}
    while spent < limit:
        if arm == "W":
            uid, route = t[len(log)], "W"
        else:
            uid, route = choose(h, t, F["now"][k], used, len(log) + 1, {"H": "H", "Mix": "Mix"}.get(arm, "T"))
        used.add(uid)
        i = home[uid]
        s, mine = S[i], state.setdefault(home[uid], {})
        g, r = s.groups[uid], reply(i, uid, s.groups[uid], "A")
        need = False
        if arm == "T2":
            need = s.ask(*s.state({**mine, g: r}))[:2] != s.ask(*s.state(mine))[:2]
        elif arm == "D":
            need = surprising(s.claims[uid], F["tiers"][uid], r)
        x = dict(story=i, uid=uid, route=route, rank=F["tiers"][uid], proposal=False, reply=r, start=spent + 1)
        if not need:
            v = verify(r, changes_decision=False, require_second=True)
        elif spent + 2 > limit:
            v = verify(r, changes_decision=True, require_second=True)
        else:
            x["second"] = reply(i, uid, g, "B")
            v = verify(r, changes_decision=True, require_second=True, second=x["second"], shared=known_shared)
        spent += v.calls
        x.update(outcome=v.state, applied=v.applied, end=spent)
        if v.applied is not None:
            mine[g] = v.applied
        log.append(x)
    return log


def loop(S, F, k, arm, reply):
    here = [s for s in S.values() if s.k == k]
    walk = Loop(here, {s.id: {u: (F["tiers"][u], F["proof"][u]) for u in s.claims} for s in here}, arm == "P")
    log = walk.run(BEST, reply)
    for n, x in enumerate(log, 1):
        x.update(route="loop", outcome="provisional", start=n, end=n)
        if x["proposal"]:
            x["group"] = sorted(map(list, next(g for g in walk.replies[x["story"]] if S[x["story"]].uid(g) == x["uid"])))
    return log


def final(S, log, q):
    """{story: {group: bool}} at budget q."""
    out = {}
    for x in log:
        if x["end"] <= q and x["applied"] is not None:
            g = frozenset(map(tuple, x["group"])) if x["proposal"] else S[x["story"]].groups[x["uid"]]
            out.setdefault(x["story"], {})[g] = x["applied"]
    return out


def snapshot(S, logs):
    """Digest of the checked graph and the refuted claims of every touched story, for every arm, scenario and budget."""
    return digest([[name, q, sorted([i, *(sorted(map(list, x)) for x in S[i].state(r))] for i, r in final(S, log, q).items())] for name, log in sorted(logs.items()) for q in QS[1:]])


PARTS = [(r, STATIC[:5]) for r in RATES] + [(r, ("D",)) for r in RATES] + [(r, LOOPS) for r in RATES] + ["control"]      # the brief's order


def scenarios(part):
    if part == "control":
        return [(f"{n}|0.05|{r}", a, 0.05, r, True, n.endswith("known")) for a in ("T2", "D") for n in (f"{a} shared known", f"{a} shared hidden") for r in REPLICAS]
    rate, arms = part
    return [(f"{a}|{rate}|{r}", a, rate, r, False, False) for a in arms for r in (REPLICAS if rate else (0,))]


def run(S, F, checker, parts):
    F["now"] = {k: {u: F["tiers"][u] for u in F["orders"][f"H/{k}"]} for k in (4, 8)}
    home, logs, clock = {u: i for i, s in S.items() for u in s.claims}, {}, Counter()
    for part in parts:
        for name, arm, rate, r, shared, known in scenarios(part):
            reply, t0 = checker.replies(rate, r, shared), time.time()
            for k in (4, 8):
                logs[f"{name}|{k}"] = loop(S, F, k, arm, reply) if arm in LOOPS else static(S, home, F, k, arm, reply, known)
            clock[arm] += time.time() - t0
    return logs, {a: round(t, 1) for a, t in clock.items()}


if __name__ == "__main__":
    with ledger("replies and locks"):
        S, F = panel(), load(HERE / "lists.json")
        if digest([F["orders"], F["tiers"]]) != F["digest"]:
            raise SystemExit("The orders changed")
        if (HERE / "locked.json").exists():
            raise SystemExit("Already locked")
        logs, clock = run(S, F, Checker(S), PARTS)
        save(HERE / "locked.json", dict(logs=logs, seconds=clock, digest=digest(logs), snapshots=snapshot(S, logs)))
        print("locked", len(logs), "logs", clock, load(HERE / "locked.json")["digest"][:16])
