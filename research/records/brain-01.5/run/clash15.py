"""What to do when a rule changes an existing answer. Policies see links, two tables, question and genders, never the reference or a category."""
from common15 import *
from collections import Counter, defaultdict
from safeguards import choose_premise, decide_after_check

POLICIES = ("arbitrary", "difference", "alert_first", "alert_only", "look_ahead")


def inverse(e, sex):
    return e[1], e[0], K.inverse_word(e[2], sex[e[0]])


def claim(e, sex):
    """A link and its exact inverse are one claim. An emitted pair that contradicts itself stays two claims."""
    return min(tuple(e), inverse(e, sex))


def look(edges, query, table):
    return trace(edges, query, lambda a, b: K.compose(a, b, table), lambda es: K.solve(sorted(es), *query, table))


def clash(edges, query, sex, old_table, new_table):
    """None unless both tables give different unique answers. Else the rivals and, for every claim, what a NO would lead to."""
    old, new = look(edges, query, old_table), look(edges, query, new_table)
    x, y = old.outcome["answer"], new.outcome["answer"]
    if x is None or y is None or x == y:
        return dict(old=x, new=y, old_status=old.outcome["status"], new_status=new.outcome["status"], clash=False)
    have, c = set(edges), lambda es: {claim(e, sex) for e in es}
    om, oy, nm, ny = c(old.must), c(old.may), c(new.must), c(new.may)
    ask = {q for q in c(edges) if {q[0], q[1]} != set(query)}                    # never the question itself
    pool = ((om - ny) | (nm - oy)) & ask
    alert = {q for q in ask if not (q in have and inverse(q, sex) in have)}
    def after_no(q):
        left = [e for e in edges if e != q and e != inverse(q, sex)]
        return decide_after_check(x, y, False, *(solve(left, query, t)["answer"] for t in (old_table, new_table)))
    no = {q: after_no(q) for q in ask}
    decisive = {q for q in pool if no[q] is not None}
    menu = dict(arbitrary=ask, difference=pool, alert_first=pool & alert or pool, alert_only=pool & alert, look_ahead=decisive & alert or decisive)
    return dict(old=x, new=y, clash=True, old_cost=old.outcome["cost"], new_cost=new.outcome["cost"], old_side=sorted((om - ny) & ask), new_side=sorted((nm - oy) & ask), alerts=sorted(alert), no=no, menu={k: sorted(v) for k, v in menu.items()})


def picked(c, key):
    """The kit's single frozen choice per policy, for the record."""
    name = lambda q: "|".join(map(str, q))
    return {p: min((name(q) for q in m), key=lambda u: digest(["brain015", key, u]), default=None) for p, m in c["menu"].items()}


def score(c, facts, sex, gold):
    """Expected outcome of every policy, averaged exactly over its equally ranked claims, for a right, a 5 % wrong and an always wrong checker."""
    grade = lambda a: "deferred" if a is None else "right" if a == gold else "wrong"
    out = {}
    for name, a in (("keep", c["old"]), ("accept", c["new"]), ("defer", None)):
        for r in ("right", "five", "flipped"):
            out[name, r] = Counter({grade(a): 1.0})
    for p, m in c["menu"].items():
        res = {"right": Counter(), "flipped": Counter()}
        for q in m:
            true = q in facts or inverse(q, sex) in facts
            res["right"][grade(None if true else c["no"][q])] += 1 / len(m)
            res["flipped"][grade(c["no"][q] if true else None)] += 1 / len(m)
        if not m:
            res = {k: Counter(deferred=1.0) for k in res}
        else:
            for v in res.values():
                v["checks"] = 1.0
        res["five"] = Counter({k: .95 * res["right"][k] + .05 * res["flipped"][k] for k in {*res["right"], *res["flipped"]}})
        for r, v in res.items():
            out[p, r] = v
    return out


def with_fallback(v, back):
    """Fill the deferred share with a policy that always answers: the comparison at full coverage."""
    d = v["deferred"]
    return Counter({k: v[k] + d * back[k] for k in ("right", "wrong")})


def totals(cases):
    """cases: [(story, outcome dict)] -> sums per policy, checker, and at full coverage."""
    out = {}
    for _, o in cases:
        for (p, r), v in o.items():
            t = out.setdefault(p, {}).setdefault(r, Counter())
            t.update(v)
            for back in ("keep", "accept"):
                for k, x in with_fallback(v, o[back, "right"]).items():
                    t["then_" + back + "_" + k] += x
    return {p: {r: {k: round(x, 3) for k, x in sorted(t.items())} for r, t in v.items()} for p, v in out.items()}


def masks(edges, query, sex, full=RULES):
    """Every rule class that all winning proofs of the full answer need, removed and restored."""
    t = look(edges, query, full)
    if t.outcome["answer"] is None:
        return
    for s in sorted(from_trace(t, join_index(tuple(range(len(SLOTS))))).slots):
        old = partial((s,))
        if solve(edges, query, old)["answer"] != t.outcome["answer"]:
            yield s, clash(edges, query, sex, old, full)
