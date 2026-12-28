"""Does disagreement point at misread links, and what would a local reread be worth? Read links choose the links, the evaluator grades afterwards.
Rule tables: what U, V and R serve in the primary runs, each story and table once. python -B point18.py [folder sealed]"""
from common18 import *
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb
MOST = 300                                                        # exact expectation up to this many equally large sets, a seeded sample of this size above


def grade(gold, x):
    return ("quiet" if x is None else "accepted") if gold is None else "open" if x is None else "right" if x == gold else "wrong"


def leaves(tr):
    """Links on cheapest proofs of the winning answers (all tied ones): on some proof, and on every one."""
    some = frozenset().union(*(tr.leaves(r) for r in tr.roots)) if tr.roots else frozenset()
    memo = {}
    def every(n):
        if n not in memo:
            memo[n] = frozenset([n]) if tr.costs[n] == 1 else frozenset.intersection(*(every(i) | every(j) for i, j in tr.parents[n]))
        return memo[n]
    return some, frozenset.intersection(*map(every, tr.roots)) if tr.roots else frozenset()


def rules_on(tr, table):
    seen, stack, out = set(), list(tr.roots), set()
    while stack:
        n = stack.pop()
        if n not in seen:
            seen.add(n)
            for i, j in tr.parents[n] if tr.costs[n] > 1 else ():
                out.add("+".join((L.words[i[2]][0], L.words[j[2]][0])))
                stack += [i, j]
    return sorted(out)


pair = lambda e: (min(e[:2]), max(e[:2]))


def main(folder=HERE, sealed=BASE / "sealed"):
    folder, sealed, began = Path(folder), Path(sealed), time.time()
    G, tell, eps = load(sealed / "gold.json")["stories"], readings(folder), {e["episode"]: e for e in load(folder / "episodes.json")}
    panel = {r["id"]: r for r in rows(folder / "panel.jsonl")}
    table = {(t["episode"], t["case"], t["rules"]): t for t in rows(folder / "tables.jsonl")}
    need, sib = defaultdict(lambda: defaultdict(set)), defaultdict(set)
    for n, c, _ in table:
        sib[n].add(c)
    for r in rows(folder / "runs.jsonl"):
        if r["route"] == "strict" and r["first"] == "rank" and r["second"] is None:
            for a in "UVR":
                need[r["episode"], r["serve"][a]][("clean " if "clean" in r["kinds"] else r["grade"] + " ") + a].add(r["snapshot"])
    views_, out, tot = [], [], Counter()
    for (n, k), where in sorted(need.items()):
        ep = eps[n]
        rules = {int(x.split("=")[0]): x.split("=")[1] for x in k.split(",") if x}
        full = L.table(tuple(ep["pair"]), rules)
        for c in sorted(sib[n]):
            t, s, gold = table[n, c, k], tell(c), G[c]["answer"]
            g = grade(gold, t["by"]["A"])
            views_.append(dict(episode=n, rules=k, case=c, hit=t["hit"]["A"], grade=g))
            if not t["hit"]["A"]:
                continue
            R = Reader(s, L.words, L.inverse)
            f = Solver(L, s, tuple(ep["pair"]), L.partial(tuple(ep["pair"])))
            solve = lambda graph: f(frozenset(graph), rules)["answer"]
            A, extra, true = R.g["A"], R.derived["A"], frozenset(map(tuple, G[c]["edges"]))
            tr = {x: L.look(R.g[x], s.query, full) for x in ("A", "A2", "A+")}
            some, every = leaves(tr["A"])
            some2 = leaves(tr["A+"])[0]
            alone = {e for e in A if e not in R.g["A2"]}
            back = {src: new for new, src in extra.items()}
            cand = {}                                             # pair -> the changes that are possible there
            for e in some & alone:
                cand.setdefault(pair(e), set()).add("remove")
            for new in some2 & set(extra):
                cand.setdefault(pair(new), set()).add("complete")
            for p in cand:                                        # both changes are lawful wherever the link has no partner
                here = [e for e in alone if pair(e) == p]
                cand[p] = [("remove", e) for e in here] + [("complete", back[e]) for e in here if e in back]
            base, cuts, size = t["by"]["A"], [], None
            def apply(ops):
                h = set(A)
                for what, e in ops:
                    h.discard(e) if what == "remove" else h.add(e)
                return h
            for size in (1, 2, 3):
                for ps in combinations(sorted(cand), size):
                    for ops in product(*(cand[p] for p in ps)):
                        x = solve(apply(ops))
                        if x != base:
                            cuts.append(dict(links=[[w, *e] for w, e in ops], answer=x))
                if cuts:
                    break
            disputed = sorted({pair(e[1:]) for q in cuts for e in q["links"]}) or sorted(cand)
            def reread(ps):
                ps = set(ps)
                return grade(gold, solve({e for e in A if pair(e) not in ps} | {e for e in true if pair(e) in ps}))
            def expect(pool, m):
                """Expected grades when m of these pairs are read again and come back right."""
                pool = sorted(pool)
                m = min(m, len(pool))
                sets = list(combinations(pool, m)) if comb(len(pool), m) <= MOST else [tuple(random.Random(f"point/{c}/{i}").sample(pool, m)) for i in range(MOST)]
                got = Counter(map(reread, sets))
                return dict(of=len(pool), used=m, exact=comb(len(pool), m) <= MOST, after={x: round(v / len(sets), 6) for x, v in sorted(got.items())})
            m = len(disputed)
            proof, link = {pair(e) for e in some}, {pair(e) for e in A}
            margin = {}
            for e, v in zip(s.edges, panel[c]["margins"]):
                margin[pair(e)] = min(v, margin.get(pair(e), v))
            low = lambda ps: sorted(ps, key=lambda p: (margin[p], p))[:m]
            wrongly = {p for p in {pair(e) for e in A ^ true}}
            fix, least = [], None                                 # evaluator: the smallest true corrections that make the answer right
            if g not in ("right", "quiet"):
                want = gold
                for least in range(1, min(4, len(wrongly) + 1)):
                    fix = [ps for ps in combinations(sorted(wrongly), least) if solve({e for e in A if pair(e) not in ps} | {e for e in true if pair(e) in ps}) == want]
                    if fix:
                        break
            row = dict(episode=n, rules=k, served_by={w: len(v) for w, v in sorted(where.items())}, case=c, reference=gold, grade=g, answers=dict(t["by"]), disputed=[list(p) for p in disputed], flagged=not cuts, smallest_changes=cuts[:40], changes_found=len(cuts),
                       proofs={x: dict(answer=tr[x].outcome["answer"], cost=tr[x].outcome["cost"], status=tr[x].outcome["status"], contenders=[[w, tr[x].costs[a, b, w]] for a, b, w in tr[x].contenders], some=sorted(map(list, leaves(tr[x])[0])), every=sorted(map(list, leaves(tr[x])[1])), rules=rules_on(tr[x], full)) for x in tr},
                       suppressed_by_B=sorted(map(list, A - R.g["B"])), derived={json.dumps(a): list(b) for a, b in sorted(extra.items())}, kinds={json.dumps(p): "spurious link" if not any(pair(e) == p for e in true) else "missing inverse" if all(e in true for e in A if pair(e) == p) else "wrong word" for p in disputed},
                       smallest_true_fixes=[[list(p) for p in ps] for ps in fix], wrong_pairs_with_partner=sorted([list(p) for p in wrongly if not any(pair(e) == p for e in alone) and any(pair(e) == p for e in A)]), wrong_pairs_never_read=sorted([list(p) for p in wrongly if p not in link]),
                       reread=dict(checks=m, disputed=reread(disputed), whole_story=reread(link | {pair(e) for e in true}), links_without_partner=expect({pair(e) for e in alone}, m), links_on_the_proof=expect(proof, m), lowest_margin_on_the_proof=reread(low(proof & set(margin))), lowest_margin_anywhere=reread(low(link)), J=grade(gold, t["by"]["J"])))
            out.append(row)
    (folder / "pointer.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out))
    sup = [v for v in views_ if v["grade"] in ("right", "wrong", "open")]
    def rate(vs):
        c = Counter(v["grade"] for v in vs)
        return dict(views=len(vs), stories=len({v["case"] for v in vs}), **c, not_right=round(1 - c["right"] / len(vs), 4) if vs else None, wrong_share=round(c["wrong"] / len(vs), 4) if vs else None)
    S = [r for r in out if r["reference"] is not None]
    def after(f):
        c = Counter()
        for r in S:
            x = f(r["reread"])
            for y, w in (x["after"].items() if isinstance(x, dict) else [(x, 1)]):
                c[r["grade"] + "->" + y] += w
        val = lambda y: (y == "right") - (y == "wrong")
        return dict(moves={y: round(v, 3) for y, v in sorted(c.items())}, net=round(sum(v * (val(y.split("->")[1]) - val(y.split("->")[0])) for y, v in c.items()), 3))
    broken = [r for r in S if r["smallest_true_fixes"]]
    inside = [any(set(map(tuple, ps)) <= set(map(tuple, r["disputed"])) for ps in r["smallest_true_fixes"]) for r in broken]
    sm = dict(rate_when_in_doubt=rate([v for v in sup if v["hit"]]), rate_otherwise=rate([v for v in sup if not v["hit"]]), unsupported={str(h): rate([v for v in views_ if v["hit"] == h and v["grade"] in ("quiet", "accepted")]) for h in (True, False)},
              share_of_errors_in_doubt={g: [sum(v["hit"] for v in sup if v["grade"] == g), sum(v["grade"] == g for v in sup)] for g in ("wrong", "open")}, disputed_kinds=dict(Counter(k for r in out for k in r["kinds"].values())), checks=sum(r["reread"]["checks"] for r in S), distinct_checks=len({(r["case"], tuple(p)) for r in S for p in r["disputed"]}), flagged=sum(r["flagged"] for r in out),
              repairable_errors=len(broken), a_smallest_true_fix_lies_inside=sum(inside), views_with_wrong_pairs_it_cannot_see=sum(bool(r["wrong_pairs_with_partner"] or r["wrong_pairs_never_read"]) for r in S), not_exact_controls=sum(not r["reread"][x]["exact"] for r in out for x in ("links_without_partner", "links_on_the_proof")),
              reread={x: after(lambda r, x=x: r[x]) for x in ("disputed", "links_without_partner", "links_on_the_proof", "lowest_margin_on_the_proof", "lowest_margin_anywhere", "whole_story", "J")}, seconds=round(time.time() - began, 1))
    save(folder / "pointer.json", sm)
    print(json.dumps(sm))


if __name__ == "__main__":
    main(*sys.argv[1:])
