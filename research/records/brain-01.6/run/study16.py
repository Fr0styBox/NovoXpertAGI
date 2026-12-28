"""Snapshots, probes, index decisions, lock, replies and scores. python -B study16.py lock|score [folder sealed]"""
from common16 import *
from collections import Counter, defaultdict
from fractions import Fraction
import plan16
from routing import rule_probes, route, support, exclusive_pick, disposition

BANKS = ("leftover", "fresh", "peer", "joint", "joint3")
COMPARE = ("accept", "keep", "defer", "X", "G")


def inverse(e, sex):
    return e[1], e[0], K.inverse_word(e[2], sex[e[0]])


def claim(e, sex):
    """A link and its exact inverse are one claim. A pair that contradicts itself stays two claims."""
    return min(tuple(e), inverse(e, sex))


def look(edges, query, table):
    return trace(edges, query, lambda a, b: K.compose(a, b, table), lambda es: K.solve(sorted(es), *query, table))


def settle(x, y):
    """The one fallback of every arm: the old answer while two answers compete, else whatever unique answer survives."""
    return x if x is not None else y


def study(edges, query, sex, base, new):
    """Everything a selector may know about one visible story: both decisions, proofs, the reciprocal view, the fact option."""
    a, b = look(edges, query, base), look(edges, query, new)
    x, y = a.outcome["answer"], b.outcome["answer"]
    have, canon = set(edges), lambda e: claim(e, sex)
    mutual = sorted(e for e in have if inverse(e, sex) in have)
    mirror = solve(mutual, query, new)["answer"]
    kind = "same" if x == y else "clash" if x is not None and y is not None else "opening" if x is None else "closing"
    out = dict(old=x, new=y, old_status=a.outcome["status"], new_status=b.outcome["status"], old_cost=a.outcome["cost"], new_cost=b.outcome["cost"], kind=kind, mirror=mirror,
               mirror_warning=mirror if kind == "opening" and mirror not in (None, y) else None, fact=None, alert=False, facts=[])
    if kind == "same":
        out["free"] = {c: y for c in COMPARE}
        return out
    om, oy = support(a, canon) if x is not None else (frozenset(), frozenset())
    nm, ny = support(b, canon) if y is not None else (frozenset(), frozenset())
    only_new = nm - oy
    out.update(old_must=sorted(om), old_may=sorted(oy), new_must=sorted(nm), new_may=sorted(ny), new_only=sorted(only_new) if kind == "clash" else None)
    out["free"] = dict(accept=y, keep=settle(x, y), defer=None if kind == "clash" else settle(x, y),
                       X=exclusive_pick(x, y, only_new) if kind == "clash" else settle(x, y), G=(y if out["old_cost"] - out["new_cost"] >= 2 else x) if kind == "clash" else settle(x, y))
    pool = (om - ny) | only_new if kind == "clash" else nm if kind == "opening" else frozenset()
    rows = []
    for q in sorted(pool):
        if {q[0], q[1]} == set(query):
            continue
        left = sorted(have - {q, inverse(q, sex)})
        after = [solve(left, query, t)["answer"] for t in (base, new)]
        if after == [x, y]:
            continue                                              # not pivotal
        back = next((e for e in have if e[0] == q[1] and e[1] == q[0]), None)
        mismatch = "contradicted" if back and back != inverse(q, sex) else "missing" if not back else None
        apart = mismatch is not None and mirror not in (None, y)
        rows.append(dict(claim=list(q), after_no=after, reverse=mismatch, views_disagree=apart, order=[mismatch is None, not apart, tie("fact", list(q))]))
    rows.sort(key=lambda r: r["order"])
    out["facts"] = rows
    if rows:
        out["fact"] = rows[0]
        out["alert"] = rows[0]["reverse"] is not None or rows[0]["views_disagree"] or mirror not in (None, y)
    return out


# Learner side -----------------------------------------------------------------
def bridge(e, plan):
    return Bridge(e["domains"], [e["rows"][u]["donor"] for u in (plan["prior"], *plan["menu"])])


def snapshots(n, e, plan, checker, truth):
    """Every attempted pair of receipts, through the real gate. The learner sees receipts only; the evaluator chooses them."""
    B, prior, menu = bridge(e, plan), plan["prior"], plan["menu"]
    F = lambda u, i: B.d[u].predictions[i].answer
    choose = lambda a: B.rank(((prior, a),), menu, policy="trace")[0]
    true = B.worlds.index(tuple(truth))
    tried = []
    def attempt(kind, first, second, world=None):
        if first is None or second and second[1] is None:
            return tried.append(dict(kind=kind, world=world, receipts=None, note="the false world gives no unique answer"))
        r = [[prior, first]] + ([second] if second else [])
        s = B.state([tuple(x) for x in r])
        tried.append(dict(kind=kind, world=world, receipts=r, rules={int(j): v for j, v in s["rules"].items()}, conflict=s["conflict"], alive=list(s["alive"]), support={int(j): list(v) for j, v in s["support"].items()}, note=None if second else "STOP"))
    a = checker[prior]
    u = plan["warm"]["trace"]["pick"]
    attempt("clean", a, [u, checker[u]] if u else None)
    for w in range(len(B.worlds)):
        if w != true:
            f = F(prior, w)
            v = choose(f) if f else None
            attempt("both, adaptive", f, [v, F(v, w)] if v else None, w)
    for f in sorted({F(prior, w) for w in range(len(B.worlds))} - {None, a}):
        v = choose(f)
        attempt("prior only", f, [v, checker[v]] if v else None)
    if u:
        for f in sorted({F(u, w) for w in range(len(B.worlds))} - {None, checker[u]}):
            attempt("donor only", a, [u, f])
    for v in menu:
        attempt("clean, fixed menu", a, [v, checker[v]])
        for f, g in sorted({(F(prior, w), F(v, w)) for w in range(len(B.worlds)) if F(prior, w) and F(v, w)} - {(a, checker[v])}):
            attempt("both, fixed menu", f, [v, g])
    seen = {}
    for t in tried:
        if t["receipts"]:
            k = tie("snapshot", n, sorted(map(tuple, t["receipts"])))[:12]
            t["id"] = k
            rules = t["rules"]
            wrong = sum(truth[j] != v for j, v in rules.items())
            t["grade"] = "no admission" if not rules else "right" if not wrong else "wrong" if wrong == len(rules) else "mixed"      # evaluator only
            seen.setdefault(k, dict(id=k, episode=n, receipts=t["receipts"], rules=rules, support=t["support"], alive=t["alive"], kinds=[]))["kinds"].append(t["kind"])
    return tried, seen


def probes(snap, worlds, banks, preds, roots, alerts):
    """One locked probe per bank, the kit's order, and two other orders on the joint bank."""
    spent, out = {roots[u] for u, _ in snap["receipts"]}, {}
    used = {u for u, _ in snap["receipts"]}
    left = [u for u in banks["menu"] if u not in used]
    three = sorted(left + banks["peer"], key=lambda u: tie("joint3", snap["id"], u))[:3]
    for b, ids in dict(leftover=left, fresh=banks["fresh"], peer=banks["peer"], joint=left + banks["peer"], joint3=three).items():
        p = rule_probes(worlds, snap["rules"], {u: preds[u] for u in ids}, roots, spent)
        out[b] = dict(bank=sorted(ids), eligible=[dict(uid=x.uid, expected=x.expected, separates=x.separates, rivals=x.alternatives, alert=alerts[x.uid]) for x in p], pick=p[0].uid if p else None)
    e = out["joint"]["eligible"]
    out["joint, hash order"] = dict(bank=out["joint"]["bank"], eligible=e, pick=min((x["uid"] for x in e), key=lambda u: tie("hash first", snap["id"], u), default=None))
    out["joint, clean reading first"] = dict(bank=out["joint"]["bank"], eligible=e, pick=min(e, key=lambda x: (x["alert"], e.index(x)))["uid"] if e else None)
    return out


def views_of(folder):
    rows = {(r := json.loads(l))["id"]: r for l in (folder / "panel.jsonl").read_text().splitlines()}
    items = {i["id"]: i for i in load(folder / "items.json")}
    def view(uid):
        i, p = items[uid], items[uid]["people"]
        return [tuple(x) for x in rows[uid]["edges"]], tuple(p.index(x) for x in i["question"]), [i["genders"][x] for x in p]
    return view


RETRO = Path("<WORK>/brain015/run/natural")            # spent 01.5 readings, already read; used as extra indexes only, always reported apart


def lock(folder=HERE, sealed=SEALED, retro=90):
    """Snapshots, all probes, all fact options and all routes. The replies used here are the receipts of the two learning questions only."""
    if (folder / "locked.json").exists():
        raise SystemExit("Already locked")
    saved = load(folder / "plans.json")
    if digest(saved["plans"]) != saved["digest"]:
        raise SystemExit("Plans changed")
    plans, roots = saved["plans"], load(folder / "registry.json")
    checker, truth = load(sealed / "checker.json"), {x["episode"]: x["truth"] for x in load(sealed / "gold.json")["episodes"]}
    eps, view = plan16.donors(folder, load(sealed / "receipts.json")), views_of(folder)
    twin = {x["episode"]: next(y["episode"] for y in load(folder / "episodes.json") if y["twin"] == x["twin"] and y["episode"] != x["episode"]) for x in load(folder / "episodes.json")}
    index = defaultdict(list)
    for x in load(folder / "indexes.json"):
        index[x["episode"]].append(x["id"])
    attempts, snaps, plansx, stories = {}, {}, {}, {}
    past, shelf = views_of(RETRO), sorted(i["id"] for i in load(RETRO / "items.json"))
    for n, p in plans.items():
        attempts[n], S = snapshots(n, eps[n], p, checker, truth[n])
        other = plans[twin[n]]
        peer = sorted([other["prior"], *other["menu"]], key=lambda u: tie("peer", n, u))[:3]
        preds = {u: [f[0] for f in fs] for q in (p, other) for u, fs in q["forecasts"].items()}
        alerts = {**other["alerts"], **p["alerts"]}
        worlds, base = list(product(*eps[n]["domains"])), partial(eps[n]["pair"])
        for k, s in S.items():
            snaps[k] = s
            if not s["rules"]:
                continue
            pr = probes(s, worlds, dict(menu=p["menu"], fresh=p["bank"], peer=peer), preds, roots, alerts)
            rk = tuple(sorted(s["rules"].items()))
            extra = sorted(shelf, key=lambda i: tie("retro", n, i))[:retro] if {"clean", "both, adaptive"} & set(s["kinds"]) else []
            for i in sorted(index[n]) + extra:
                if (i, rk) not in stories:
                    new, there = table_of(eps[n]["pair"], s["rules"]), (past if i in shelf else view)(i)
                    if i in shelf and solve(there[0], there[1], base)["answer"] == solve(there[0], there[1], new)["answer"]:
                        stories[i, rk] = None                     # nothing to decide
                    else:
                        stories[i, rk] = study(*there, base, new)
                v = stories[i, rk]
                if v is None:
                    continue
                fact, rule = v["fact"], pr["joint"]["pick"]
                plansx[f"{k}|{i}"] = dict(episode=n, snapshot=k, index=i, set="retrospective" if i in shelf else "fresh", study=v, fact=fact and fact["claim"], alert=v["alert"], route=route(fact, rule, v["alert"]), route3=route(fact, pr["joint3"]["pick"], v["alert"]),
                                          rule_first="RULE" if rule else "FACT" if fact else "STOP")
            snaps[k]["probes"] = pr
    body = json.loads(json.dumps(dict(attempts=attempts, snapshots=snaps, scenarios=plansx)))
    save(folder / "locked.json", dict(body, digest=digest(body)))
    print("snapshots", len(snaps), "with rules", sum(bool(s["rules"]) for s in snaps.values()), "scenarios", len(plansx), Counter(t["kind"] + ": " + t.get("grade", t["note"] or "") for a in attempts.values() for t in a))
    for part in ("fresh", "retrospective"):
        P = [x for x in plansx.values() if x["set"] == part]
        print(part, "alerts with both options", sum(x["alert"] and bool(x["fact"]) and bool(snaps[x["snapshot"]]["probes"]["joint"]["pick"]) for x in P), "scenarios", len(P))
    print("routes", Counter(x["route"] for x in plansx.values()), "kinds", Counter(x["study"]["kind"] for x in plansx.values()), "both options", sum(bool(x["fact"]) and bool(snaps[x["snapshot"]]["probes"]["joint"]["pick"]) for x in plansx.values()), "alerts", sum(x["alert"] for x in plansx.values()))


if __name__ == "__main__":
    a = [Path(x) for x in sys.argv[2:4]]
    if sys.argv[1] == "lock":
        with ledger("lock snapshots, probes and routes"):
            lock(*a)
    else:
        import score16
        with ledger("score"):
            score16.main(*a)
