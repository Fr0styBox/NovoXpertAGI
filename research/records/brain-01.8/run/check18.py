"""Checks on one finished folder: renumbered people, cache off, second solver, proofs of every changed answer, controls that must fail. python -B check18.py [folder sealed]"""
from common18 import *
from collections import Counter, defaultdict
import mini_kin
import study17_lessons as study17
from study18 import raw, sets_of


def renumbered(folder, stories):
    """The same read links with other person numbers and another order of links."""
    def one(uid):
        e, q, sex = stories(uid)
        p = list(range(len(sex)))
        random.Random("again/" + uid).shuffle(p)
        s = [None] * len(p)
        for i, x in enumerate(p):
            s[x] = sex[i]
        e = [(p[a], p[b], w) for a, b, w in e]
        random.Random("links/" + uid).shuffle(e)
        return e, (p[q[0]], p[q[1]]), s
    return one


def differ(a, b, name):
    """The comparison used below. It looks at both sides and fails loudly on missing, extra or repeated keys."""
    ka, kb = [k for k, _ in a], [k for k, _ in b]
    if len(set(ka)) != len(ka) or len(set(kb)) != len(kb):
        raise ValueError(name + ": repeated key")
    if set(ka) != set(kb):
        raise ValueError(name + ": different keys")
    b = dict(b)
    return sum(v != b[k] for k, v in a)


def main(folder=HERE, sealed=BASE / "sealed"):
    folder, sealed = Path(folder), Path(sealed)
    out, began = {}, time.time()
    locked, stories, reg, answers, G = load(folder / "locked.json"), view_of(folder), load(folder / "registry.json"), load(sealed / "answers.json"), load(sealed / "gold.json")
    E = locked["episodes"]
    # 1 and 2. The whole choice again, on renumbered people, with a new desk (nothing kept) for every lesson.
    other, plain = renumbered(folder, stories), json.loads
    same, compared = 0, 0
    for ep in load(folder / "episodes.json"):
        n = ep["episode"]
        ask = lambda u: raw(answers[u]["{},{}".format(*stories(u)[1])])
        first = desk_of(dict(ep), other, reg)
        tried, S = study17.snapshots(n, ep, first, ask, G["truth"][n])
        for k, s in S.items():
            if s["rules"]:
                Desk.earns.__defaults__[0].clear()
                desk = first if len(first.more) else first
                cold = Desk(desk.W, desk.standard, lambda u, d=desk: list(d.extra(u).values()))
                got = json.loads(json.dumps(study17.questions(cold, ep, s)))
                compared += 1
                same += got == E[n]["snapshots"][k]["plan"] and json.loads(json.dumps(s["rules"])) == E[n]["snapshots"][k]["rules"]
        if set(S) != set(E[n]["snapshots"]):
            raise SystemExit("Other lessons after renumbering")
    out["same_choices_after_renumbering_and_without_cache"] = [same, compared]
    # 3. A second solver, written apart, under other names for every word and type, on every row and every readout.
    T, tell = rows(folder / "tables.jsonl"), readings(folder)
    pair = {n: e["pair"] for n, e in E.items()}
    rng, W1, T1 = random.Random("other names"), sorted(L.words), sorted(L.inverse)
    w2, t2 = dict(zip(W1, rng.sample([f"w{i}" for i in range(len(W1))], len(W1)))), dict(zip(T1, rng.sample([f"t{i}" for i in range(len(T1))], len(T1))))
    words = {w2[w]: (t2[t], s) for w, (t, s) in L.words.items()}
    M = Lang(words, {t2[a]: t2[b] for a, b in L.inverse.items()}, {x: w for w, x in words.items()}, {(t2[a], t2[b]): t2[c] for (a, b), c in L.rules.items()}, [[(t2[a], t2[b]) for a, b in s] for s in L.slots], mini_kin.make(words, {x: w for w, x in words.items()}))
    home, kept = {v: k for k, v in w2.items()}, {}
    def other_way(n, u, k):
        if u not in kept:
            s = tell(u)
            f = lambda es: es and [(a, b, w2[w]) for a, b, w in es]
            s = Story(f(s.edges), s.evidence, s.query, s.sexes, f(s.joint), f(s.loose), f(s.sharp))
            kept[u] = s, Reader(s, M.words, M.inverse), {}
        s, r, seen = kept[u]
        table = M.table(pair[n], {int(x.split("=")[0]): t2[x.split("=")[1]] for x in k.split(",") if x})
        by, hit = r.answers(lambda g: M.solve(g, s.query, table))
        z = M.solve(r.g["A"], s.query, table)
        return [home.get(z["answer"]), z["status"], z["cost"], {d: home.get(x) for d, x in by.items()}, hit]
    def rules(n, k):
        return L.table(pair[n], {int(x.split("=")[0]): x.split("=")[1] for x in k.split(",") if x})
    a = [((t["episode"], t["case"], t["rules"]), [t["answer"], t["status"], t["cost"], t["by"], t["hit"]]) for t in T]
    b = [((t["episode"], t["case"], t["rules"]), other_way(t["episode"], t["case"], t["rules"])) for t in T]
    out["second_solver_under_other_names"] = dict(cells=len(a), readouts=len(T[0]["by"]), different=differ(a, b, "solver"))
    # 4. The comparison itself must notice an altered value, a swapped key, a missing row, a repeated row and a repeated origin.
    ctrl = {}
    k = next(i for i, (_, v) in enumerate(a) if v[0])
    ctrl["altered value"] = differ(a, [(x, ["changed", *v[1:]] if i == k else v) for i, (x, v) in enumerate(b)], "control") == 1
    m = next(i for i in range(len(b)) if b[i][1] != b[k][1])
    swapped = list(b); swapped[k], swapped[m] = (b[k][0], b[m][1]), (b[m][0], b[k][1])
    ctrl["swapped values"] = differ(a, swapped, "control") == 2
    for name, x in (("missing row", b[1:]), ("repeated row", b + b[:1]), ("renamed key", [(("e?",) + b[0][0][1:], b[0][1])] + b[1:])):
        try:
            differ(a, x, "control"); ctrl[name] = False
        except ValueError:
            ctrl[name] = True
    d = Donor("x", "root", ("y",) * 4, (frozenset(),) * 4)
    try:
        view(tuple(product("ab", "cd")), [Obs(d, "TERM", "y", "receipt"), Obs(d, "NO", "y", "challenge")]); ctrl["repeated origin"] = False
    except ValueError:
        ctrl["repeated origin"] = True
    out["controls_noticed"] = ctrl
    # 5. Proof of every answer that differs between R and V: rules on all or on some cheapest proofs, and the answer without each learned value.
    table = {x: v for x, v in a}
    proofs = []
    gold = {u: x["answer"] for u, x in G["stories"].items()}
    seen = set()
    for r in rows(folder / "runs.jsonl"):
        if r["route"] != "strict" or r["first"] != "rank" or r["second"] is not None:
            continue
        n, x, y = r["episode"], r["arms"]["R"]["served"], r["arms"]["V"]["served"]
        if x == y:
            continue
        for c in sorted({t["case"] for t in T if t["episode"] == n}):
            new, was = table[n, c, key(x)], table[n, c, key(y)]
            if new[0] == was[0]:
                continue
            e, q, _ = stories(c)
            tr = L.look(e, q, rules(n, key(x)))
            where = {k_: j for j, s in enumerate(pair[n]) for k_ in L.slots[s]}
            def go(node, need):
                if tr.costs[node] == 1:
                    return frozenset()
                parts = [go(i, need) | go(j, need) | ({where[k_]} if (k_ := (L.words[i[2]][0], L.words[j[2]][0])) in where else frozenset()) for i, j in tr.parents[node]]
                return frozenset.intersection(*parts) if need else frozenset.union(*parts)
            must, may = (sorted(go(tr.roots[0], f)) for f in (True, False)) if len(tr.roots) == 1 else ([], [])
            without = {j: table[n, c, key({i: v for i, v in x.items() if i != j})] for j in x}
            proofs.append(dict(episode=n, snapshot=r["snapshot"], grade=r["grade"], case=c, before=was, after=new, reference=gold[c], on_every_cheapest_proof=must, on_some_cheapest_proof=may, without_slot=without, end_terms={node[2]: cost for node, cost in tr.costs.items() if node[:2] == tuple(q)}))
            for j in must:                                  # removal of a value on every cheapest proof must change answer or cost
                if without[str(j)] == new:
                    raise SystemExit("A necessary value was not necessary")
    (folder / "proofs.jsonl").write_text("".join(json.dumps(p) + "\n" for p in proofs))
    out["changed_answers_with_proof"] = len(proofs)
    out["changed_answers_lost_when_the_learned_value_is_removed"] = sum(any(v[0] != p["after"][0] for v in p["without_slot"].values()) for p in proofs)
    out["seconds"] = round(time.time() - began, 1)
    ok = same == compared and not out["second_solver_under_other_names"]["different"] and all(ctrl.values())
    save(folder / "checks.json", dict(out, ok=ok))
    print(json.dumps(dict(out, ok=ok)))


if __name__ == "__main__":
    main(*sys.argv[1:])
