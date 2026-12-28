"""Lesson and question functions of 01.7, copied without a change of content: snapshots, questions, shown, wrong_term."""
from common18 import *
from collections import Counter, defaultdict

NOISE = 1 / 20


def snapshots(n, ep, desk, answer, truth):
    """Every attempted pair of receipts through the real gate, the menu story chosen again after a changed first receipt."""
    W, prior, menu = desk.W, ep["prior"], ep["menu"]
    B = bridge(ep["domains"], [desk.standard[u] for u in (prior, *menu)])
    F = lambda u, i: desk.standard[u].ans[i]
    choose = lambda a: B.rank(((prior, a),), menu, policy="trace")[0]
    true, tried, seen = W.index(tuple(truth)), [], {}

    def attempt(kind, first, pick, second, world=None):
        if first is None or pick and second is None:
            return tried.append(dict(kind=kind, world=world, receipts=None, note="no unique answer"))
        if not pick:
            return tried.append(dict(kind=kind, world=world, receipts=[[prior, first]], note="STOP"))
        r = [[prior, first], [pick, second]]
        rules, support, alive = gate(W, [(desk.standard[u], a) for u, a in r])
        s = B.state([tuple(x) for x in r])
        if (dict(s["rules"]), set(s["alive"])) != (rules, set(alive)):
            raise SystemExit("The two gates disagree")
        wrong = sum(truth[j] != v for j, v in rules.items())
        grade = "no admission" if not rules else "right" if not wrong else "wrong" if wrong == len(rules) else "mixed"          # evaluator only
        k = tie("snapshot", n, sorted(map(tuple, r)))[:12]
        tried.append(dict(kind=kind, world=world, receipts=r, id=k, rules=rules, grade=grade, conflict=not alive))
        seen.setdefault(k, dict(id=k, episode=n, receipts=r, rules=rules, support={j: sorted(v) for j, v in support.items()}, alive=sorted(alive), kinds=[]))["kinds"].append(kind)
    a = answer(prior)
    u = choose(a) if a in desk.standard[prior].ans else None
    attempt("clean", a, u, u and answer(u))
    for w in range(len(W)):
        if w != true:
            f = F(prior, w)
            v = choose(f) if f else None
            attempt("both false, one false world", f, v, v and F(v, w), w)
    for f in sorted(set(desk.standard[prior].ans) - {None, a}):
        v = choose(f)
        attempt("prior false", f, v, v and answer(v))
    if u:
        for f in sorted(set(desk.standard[u].ans) - {None, answer(u)}):
            attempt("menu story false", a, u, f)
    return tried, seen


def questions(desk, ep, snap):
    """The first question and every conditional second question, before any reply."""
    used = {u for u, _ in snap["receipts"]}
    bank, spent = sorted({*ep["menu"], *ep["unscreened"]} - used), {desk.standard[u].root for u in used}
    lesson = {int(j): v for j, v in snap["rules"].items()}
    rows, extended = desk.first(lesson, bank, spent)
    out = dict(bank=bank, first=dict(eligible=rows, extended=extended, pick=rows[0] if rows else None, by_hash=min(rows, key=lambda r: tie("first by hash", snap["id"], r["uid"])) if rows else None), second={}, spare={})
    for f in rows:
        q, then = desk.find(f["uid"]), {}
        for z in L.order if f in (out["first"]["pick"], out["first"]["by_hash"]) or not extended else ():
            if z != f["expected"] and surviving(desk.W, q, "TERM", z):
                pool, more = desk.again(q, z, bank, lesson, spent)
                then[z] = dict(pool=pool, extended=more, rank=pool[0]["uid"] if pool else None, by_hash=min(pool, key=lambda r: tie("second by hash", snap["id"], r["uid"]))["uid"] if pool else None)
        out["second"][f["uid"]] = then
    if rows:
        q = desk.find(rows[0]["uid"])
        for j in lesson:
            if j not in desk.exposes(q, lesson):
                more, ext = desk.first(lesson, [u for u in bank if desk.standard[u].root != q.root], spent, needs=j)
                out["spare"][j] = dict(eligible=more, extended=ext, pick=more[0]["uid"] if more else None)
    return out


def shown(desk, ep):
    """What a selector may see, for the input digest."""
    f = lambda d: [d.uid, d.root, d.ans, [sorted(s) for s in d.slots]]
    return dict(worlds=desk.W, standard={u: f(d) for u, d in desk.standard.items()}, other={u: {x: f(d) for x, d in m.items()} for u, m in desk.more.items()}, where=desk.where, searched=ep.get("searched", {}))


# Evaluator side ----------------------------------------------------------------
def wrong_term(uid, true):
    """The prelocked false term of one question inside the legal alphabet."""
    i, n = L.order.index(true), len(L.order)
    return L.order[(i + 1 + int(tie("false term", uid), 16) % (n - 1)) % n]


SHOW = ("status", "lesson", "kept", "candidate", "served", "flags", "alive", "branches", "preview", "support")
