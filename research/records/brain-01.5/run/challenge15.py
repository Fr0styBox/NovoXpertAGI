"""Clash study: constructed challenge and natural readings. python -B challenge15.py make|lock|score"""
from clash15 import *
from make15 import chain_edges

CATS, FAULTS, CELL = ("repair", "harm", "neither", "answer becomes open", "open becomes wrong", "right beside an irrelevant fault"), ("wrong rule", "wrong link", "both"), 4
ONE_SIDED = 135 / (135 + 42)                                      # share of false links read in one direction only, 01.3 readings


def planted(rng, edges, sex, query):
    """One false claim in place of a true one or on a new pair, in one direction or with its inverse."""
    pairs = sorted({(a, b) for a, b, _ in edges if a < b})
    n = len(sex)
    free = [(a, b) for a in range(n) for b in range(n) if a != b and (a, b) not in pairs and (b, a) not in pairs and {a, b} != set(query)]
    a, b = rng.choice(free) if free and rng.random() < .5 else rng.choice(pairs)
    if rng.random() < .5:
        a, b = b, a
    have = {w for x, y, w in edges if (x, y) == (a, b)}
    w = rng.choice([w for w in K.WORDS if w in K.LEXICON and K.LEXICON[w][1] == sex[b] and w not in have])
    out = [e for e in edges if e[:2] != (a, b)]
    if rng.random() >= ONE_SIDED:
        out = [e for e in out if e[:2] != (b, a)] + [(b, a, K.inverse_word(w, sex[a]))]
    return sorted({*out, (a, b, w)}), (a, b, w)


def make(folder=HERE / "challenge", sealed=SEALED / "challenge", seed=SEED, seconds=100):
    if (folder / "cases.json").exists():
        raise SystemExit("Already made")
    rng, began, cells, cases, hidden, tried = random.Random(f"{seed}/challenge"), time.time(), Counter(), [], {}, 0
    while time.time() - began < seconds and any(cells[c, f] < CELL for c in CATS for f in FAULTS):
        tried += 1
        people = G.build_family(rng, generations=rng.choice((4, 5)))
        graph, k = G.stated_graph(people), rng.choice((5, 6, 7))
        path = [rng.randrange(len(people))]
        while len(path) <= k and (free := [o for o, _ in graph[path[-1]] if o not in path]):
            path.append(rng.choice(free))
        if len(path) <= k or not (gold := G.relation(people[path[0]], people[path[-1]])):
            continue
        sex, query = [people[p].gender for p in path], (0, k)
        edges = chain_edges(people, path)
        for i in range(k - 1):                                    # some true shortcuts, so that proofs can compete
            j = i + rng.choice((2, 3))
            if rng.random() < .7 and j <= k and (i, j) != (0, k) and (w := G.relation(people[path[i]], people[path[j]])) and w in K.LEXICON:
                edges += [(i, j, w), (j, i, K.inverse_word(w, sex[i]))]
        facts = sorted(set(edges))
        if solve(facts, query, RULES)["answer"] != gold:
            continue
        for fault in FAULTS:
            hit = None
            for _ in range(1 if fault == "wrong rule" else 14):          # many faults on one family, at most one case kept per fault type
                e, link = planted(rng, facts, sex, query) if fault != "wrong rule" else (facts, None)
                for slot in rng.sample(range(len(SLOTS)), len(SLOTS)):
                    key = SLOTS[slot][0]
                    value = RULES[key]
                    if fault != "wrong link":
                        value = rng.choice([t for t in TYPES if t != value and (partner(key) != key or K.INVERSE_TYPE[t] == t)])
                    base = partial((slot,))
                    table = {**base, **fill(slot, value)}
                    x, y = solve(e, query, base), solve(e, query, table)
                    if x["answer"] == y["answer"]:
                        continue
                    r = lambda z: "open" if z["answer"] is None else "right" if z["answer"] == gold else "wrong"
                    cat = {("wrong", "right"): CATS[0], ("right", "wrong"): CATS[1], ("wrong", "wrong"): CATS[2], ("right", "open"): CATS[3], ("wrong", "open"): CATS[3], ("open", "wrong"): CATS[4]}.get((r(x), r(y)))
                    if (r(x), r(y)) == ("open", "right") and link and claim(link, sex) not in {claim(z, sex) for z in look(e, query, table).may}:
                        cat = CATS[5]
                    if cat and cells[cat, fault] < CELL and (hit is None or CATS.index(cat) < CATS.index(hit[0])):
                        hit = cat, e, link, slot, value
                if hit and hit[0] in CATS[:3]:
                    break
            if hit is None:
                continue
            cat, e, link, slot, value = hit
            cells[cat, fault] += 1
            uid = tie("challenge", seed, tried, fault)[:12]
            cases.append(dict(id=uid, edges=e, query=query, genders=sex, slot=slot, value=value))
            hidden[uid] = dict(category=cat, fault=fault, gold=gold, facts=facts, link=link)
    cases.sort(key=lambda c: c["id"])
    folder.mkdir(exist_ok=True); sealed.mkdir(exist_ok=True)
    save(folder / "cases.json", cases); save(sealed / "hidden.json", dict(cases=hidden, tried=tried, empty=[[c, f] for c in CATS for f in FAULTS if not cells[c, f]], cells=[[c, f, cells[c, f]] for c in CATS for f in FAULTS]))
    print("cases", len(cases), "tried", tried, "seconds", round(time.time() - began, 1), {c[:12] + "/" + f: cells[c, f] for c in CATS for f in FAULTS})


def flat(c):
    return dict(c, no=[[list(q), a] for q, a in sorted(c["no"].items())]) if c["clash"] else c


def thaw(c):
    if not c["clash"]:
        return c
    q = lambda x: tuple(x)
    return dict(c, no={q(k): a for k, a in c["no"]}, menu={p: [q(x) for x in m] for p, m in c["menu"].items()})


def lock(natural=HERE / "natural", challenge=HERE / "challenge"):
    """Rivals, pools, choices and what a NO would lead to. No reference, no category, no family record is opened."""
    out = dict(natural=[], challenge=[])
    items = {i["id"]: i for i in load(natural / "items.json")}
    for l in (natural / "panel.jsonl").read_text().splitlines():
        r = json.loads(l)
        it = items[r["id"]]
        sex, q, e = [it["genders"][x] for x in it["people"]], tuple(it["people"].index(x) for x in it["question"]), [tuple(x) for x in r["edges"]]
        for s, c in masks(e, q, sex):
            out["natural"].append(dict(id=r["id"], slot=s, picks=picked(c, r["id"] + str(s)) if c["clash"] else None, **flat(c)))
    for c in load(challenge / "cases.json"):
        base = partial((c["slot"],))
        z = clash([tuple(x) for x in c["edges"]], tuple(c["query"]), c["genders"], base, {**base, **fill(c["slot"], c["value"])})
        out["challenge"].append(dict(id=c["id"], slot=c["slot"], picks=picked(z, c["id"]) if z["clash"] else None, **flat(z)))
    save(HERE / "clashes.json", dict(rows=out, digest=digest(json.loads(json.dumps(out)))))
    print({k: (len(v), sum(x["clash"] for x in v), len({x["id"] for x in v if x["clash"]})) for k, v in out.items()})


def spread(cases, value, rounds=2000):
    """95 % interval of a sum over cases, resampling whole stories."""
    by = defaultdict(float)
    for i, o in cases:
        by[i] += value(o)
    v, rng = list(by.values()), random.Random(SEED)
    s = sorted(sum(rng.choices(v, k=len(v))) for _ in range(rounds)) if v else [0]
    return [round(sum(v), 3), round(s[int(.025 * len(s))], 3), round(s[int(.975 * len(s)) - (len(s) > 1)], 3)]


def study(rows, info):
    """info(id) -> facts, sex, gold, category."""
    cases, detail, kinds, stories = [], [], Counter(), defaultdict(set)
    for r in rows:
        facts, sex, gold, extra = info(r["id"])
        g = lambda a: "open" if a is None else "right" if a == gold else "wrong"
        kind = g(r["old"]) + ">" + g(r["new"])
        kinds[kind] += 1
        stories[kind].add(r["id"])
        d = dict(id=r["id"], slot=r["slot"], kind=kind, old=r["old"], new=r["new"], reference=gold, clash=r["clash"], **extra)
        if r["clash"]:
            c = thaw(r)
            o = score(c, facts, sex, gold)
            cases.append((r["id"], o))
            true = {q: q in facts or inverse(q, sex) in facts for q in c["no"]}
            d.update(old_cost=c["old_cost"], new_cost=c["new_cost"], alerts=[list(q) for q in c["alerts"]], claims=[dict(claim=list(q), true=true[q], after_no=c["no"][q], in_policies=[p for p in POLICIES if q in c["menu"][p]]) for q in sorted(c["no"])], picks=r["picks"], outcomes=[dict(policy=p, checker=k, **{x: round(y, 6) for x, y in v.items()}) for (p, k), v in o.items()])
        detail.append(d)
    val = lambda p, r, back=None: lambda o: (lambda v: v["right"] - v["wrong"])(with_fallback(o[p, r], o[back, "right"]) if back else o[p, r])
    diff = lambda a, b, r: (lambda f, g: lambda o: f(o) - g(o))(val(a, r, "keep"), val(b, r, "keep"))
    out = dict(changes=dict(kinds), stories={k: len(v) for k, v in stories.items()}, clashes=len(cases), clash_stories=len({i for i, _ in cases}), totals=totals(cases),
               right_minus_wrong_at_full_coverage={f"{p}, else {b}, {r}": spread(cases, val(p, r, b)) for p in POLICIES for b in ("keep", "accept") for r in ("right", "five", "flipped")} | {p: spread(cases, val(p, "right")) for p in ("keep", "accept")},
               differences_at_full_coverage={f"{a} - {b}, {r}": spread(cases, diff(a, b, r)) for a, b in (("alert_first", "keep"), ("alert_first", "difference"), ("look_ahead", "alert_first"), ("alert_only", "alert_first"), ("difference", "arbitrary"), ("accept", "keep")) for r in ("right", "five", "flipped")})
    return out, detail


def finish():
    saved = load(HERE / "clashes.json")
    if digest(saved["rows"]) != saved["digest"]:
        raise SystemExit("The locked choices changed")
    items, gold, hidden, cases = {i["id"]: i for i in load(HERE / "natural/items.json")}, load(SEALED / "natural/gold.json"), load(SEALED / "challenge/hidden.json"), {c["id"]: c for c in load(HERE / "challenge/cases.json")}
    def nat(i):
        p = items[i]["people"]
        return {(p.index(a), p.index(b), w) for a, w, b in gold[i]["edges"]}, [items[i]["genders"][x] for x in p], gold[i]["answer"], {}
    def con(i):
        h = hidden["cases"][i]
        return {tuple(x) for x in h["facts"]}, cases[i]["genders"], h["gold"], dict(category=h["category"], fault=h["fault"])
    N, nd = study(saved["rows"]["natural"], nat)
    C, cd = study(saved["rows"]["challenge"], con)
    C["by_fault"] = {f: study([r for r in saved["rows"]["challenge"] if hidden["cases"][r["id"]]["fault"] == f], con)[0]["totals"] for f in FAULTS}
    C["cells"], C["empty_cells"], C["tried"] = hidden["cells"], hidden["empty"], hidden["tried"]
    base = []
    for l in (HERE / "natural/panel.jsonl").read_text().splitlines():
        r = json.loads(l)
        f, sex, g, _ = nat(r["id"])
        e = [tuple(x) for x in r["edges"]]
        q = tuple(items[r["id"]]["people"].index(x) for x in items[r["id"]]["question"])
        a = solve(e, q, RULES)["answer"]
        base.append((set(e) == f, a == g, a is not None and a != g))
    N["reading"] = dict(stories=len(base), exact=sum(b[0] for b in base), right=sum(b[1] for b in base), wrong=sum(b[2] for b in base))
    save(HERE / "clash-metrics.json", dict(natural=N, challenge=C)); save(HERE / "clash-detail.json", dict(natural=nd, challenge=cd))
    for k, v in (("NATURAL", N), ("CHALLENGE", C)):
        print(k, v["changes"], v["stories"], "clashes", v["clashes"], "stories", v["clash_stories"])
        for p, t in v["totals"].items():
            print("  ", p, {r: {x: t[r].get(x, 0) for x in ("right", "wrong", "deferred", "checks", "then_keep_right", "then_keep_wrong")} for r in t})
        print("  ", v["differences_at_full_coverage"])


if __name__ == "__main__":
    with ledger("clash study: " + sys.argv[1]):
        {"make": make, "lock": lock, "score": finish}[sys.argv[1]]()
