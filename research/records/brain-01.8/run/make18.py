"""Evaluator: the panel, from true relations only. No selector score is consulted. python -B make18.py [folder sealed twins siblings seed]"""
from common18 import *
from collections import Counter
import ast

LENGTHS = (3, 3, 3, 4, 4, 4, 5, 5, 6, 7, 8, 8, 9)          # the length law of 01.6
SHORT = tuple(k for k in LENGTHS if k <= 5)
MOST_PAIRS = 60


def chain_edges(people, path):
    words = [G.relation(people[a], people[b]) for a, b in zip(path, path[1:])]
    return [(i, i + 1, w) for i, w in enumerate(words)] + [(i + 1, i, K.inverse_word(w, people[path[i]].gender)) for i, w in enumerate(words)]


def draw(rng, count, lengths, bare=False, traced=False):
    """`count` stories, one per family. Accepted by the study's own rule only: the full table gives the true relation without a tie, or, for an unsupported one, there is no relation and no path."""
    out, seen, tried = [], set(), Counter()
    while len(out) < count:
        people = G.build_family(rng, generations=rng.choice((4, 5)))
        graph = G.stated_graph(people)
        for _ in range(25):
            tried["paths"] += 1
            k, path = rng.choice(lengths), [rng.randrange(len(people))]
            while len(path) <= k and (free := [o for o, _ in graph[path[-1]] if o not in path]):
                path.append(rng.choice(free))
            if len(path) <= k:
                tried["too short"] += 1
                continue
            target = G.relation(people[path[0]], people[path[-1]])
            if (target is None) != bare:
                tried["other kind"] += 1
                continue
            edges = chain_edges(people, path)
            words = tuple(e[2] for e in edges[:k])
            if words in seen and not bare:
                tried["same words"] += 1
                continue
            got = L.solve(edges, (0, k), RULES)
            if got["answer"] != target or got["status"] != ("no_path" if bare else "answered"):
                tried["table disagrees"] += 1
                continue
            seen.add(words)
            x = dict(people=people, path=path, words=words, k=k, edges=edges, target=target)
            if traced:
                every = {key_: s for s, ks in enumerate(L.slots) for key_ in ks}
                x["used"] = from_trace(L.look(edges, (0, k), RULES), lambda a, b: every.get((K.LEXICON[a][0], K.LEXICON[b][0]))).slots
            out.append(x)
            break
    return out, tried


LIVE = tuple(sorted({t for k in RULES for t in k}))                 # types that some rule can take further
DOMAIN = {}


def domain(slot, pool, seed):
    """The true type and the two decoys under which most short chains with this slot still get some answer (rule of 01.6), all in one hash order."""
    if slot not in DOMAIN:
        first, true = L.slots[slot][0], RULES[L.slots[slot][0]]
        if (K.INVERSE_TYPE[first[1]], K.INVERSE_TYPE[first[0]]) == first:
            values = [t for t in LIVE if K.INVERSE_TYPE[t] == t]
            if true not in values or len(values) != 2:
                raise SystemExit("Unexpected self-inverse slot")
        else:
            mine = [x for x in pool if slot in x["used"]][:60]
            known = lambda t: sum(L.solve(x["edges"], (0, x["k"]), {**RULES, **L.fill(slot, t)})["answer"] is not None for x in mine)
            values = [true, *sorted((t for t in LIVE if t != true), key=lambda t: (-known(t), tie(seed, "decoy", slot, t)))[:2]]
        DOMAIN[slot] = tuple(sorted(values, key=lambda t: tie(seed, "order", slot, t)))
    return DOMAIN[slot]


def opportunity(W, true, p, m):
    """Can this prior and this menu story admit both slots, rightly, and also with exactly one of them wrong? The real gate on true links."""
    def both(i):
        a, b = p.ans[i], m.ans[i]
        return a is not None and b is not None and gate(W, [(p, a), (m, b)])[0] == dict(enumerate(W[i]))
    return both(true) and any(both(i) for i, w in enumerate(W) if sum(x != y for x, y in zip(w, W[true])) == 1)


def double_fault(W, true, p, m):
    """Worlds with every slot wrong in which this pair of stories admits both wrong values. The real gate on true links."""
    out = []
    for i, w in enumerate(W):
        a, b = p.ans[i], m.ans[i]
        if all(x != y for x, y in zip(w, W[true])) and a is not None and b is not None and gate(W, [(p, a), (m, b)])[0] == dict(enumerate(w)):
            out.append(i)
    return out


def write(gen, used, houses, x, rng):
    """The study's words for one chosen chain with two or more extra sentences, unused wording and family, people renumbered by a sealed permutation."""
    gen.chain = lambda length, tries=None: (x["people"], x["path"], list(x["words"]), x["target"] or "son")
    for _ in range(300):
        row = gen.story(x["k"], "x", 0, "distractors")
        if not row or (w := old.masked(row["story"])) in used:
            continue
        sexes, edges, ask = old.gold(row, K)
        names = list(sexes)
        if frozenset(names) in houses:
            continue
        order = names[:]
        rng.shuffle(order)
        at = {n: i for i, n in enumerate(order)}
        true, q = [(at[a], at[b], w_) for a, w_, b in edges], (at[ask[0]], at[ask[1]])
        if L.solve(true, q, RULES)["answer"] != x["target"]:
            continue                                                    # an extra sentence would change the reference answer
        used.add(w)
        houses.add(frozenset(names))
        # Sealed answers to every ordered question of this story: the family tree between people of the chain, the reference table on true links for the others.
        # Three separate records per question: a direct link in the text, the family tree (people of the chain only), full composition on true links.
        said, clash, direct = {}, 0, {(a, b): w_ for a, b, w_ in true}
        for a in names:
            for b in names:
                if a != b:
                    s = L.solve(true, (at[a], at[b]), RULES)["answer"]
                    i, j = names.index(a), names.index(b)
                    chain = i <= x["k"] and j <= x["k"]
                    t = G.relation(x["people"][x["path"][i]], x["people"][x["path"][j]]) if chain else None
                    clash += chain and s is not None and s != t
                    said[f"{at[a]},{at[b]}"] = dict(composition=s, tree=t, in_tree=chain, text=direct.get((at[a], at[b])))
        return dict(text=row["story"], people=order, genders={n: sexes[n] for n in order}, question=ask), true, said, clash
    raise SystemExit("No unused wording")


def main(folder=HERE, sealed=BASE / "sealed", twins=4, siblings=48, seed=SEED):
    twins, siblings, folder, sealed = int(twins), int(siblings), Path(folder), Path(sealed)
    if (folder / "items.json").exists():
        raise SystemExit("Already made")
    clock, times = time.time(), {}
    def lap(n):
        nonlocal clock
        times[n], clock = round(time.time() - clock, 1), time.time()
    R = lambda what: random.Random(f"{seed}/{what}")
    pool, t1 = draw(R("donors"), 420 if twins > 1 else 260, SHORT, traced=True)
    shelf, t2 = draw(R("unscreened donors"), 60 * twins, SHORT, traced=True)
    lap("donor pools")
    pairs = sorted(((a, b) for a in range(len(L.slots)) for b in range(len(L.slots)) if a != b), key=lambda p: tie(seed, "pair", p))
    plan, log, taken, load_ = [], [], set(), Counter()
    for t in range(twins):
        for pair in pairs:
            if load_[tuple(sorted(pair))] or max(load_[pair[0]], load_[pair[1]]) >= 2:
                continue
            if len(log) >= MOST_PAIRS:
                break
            dom, both = tuple(domain(s, pool, seed) for s in pair), set(pair)
            W, truth = tuple(product(*dom)), tuple(RULES[L.slots[s][0]] for s in pair)
            true, touch = W.index(truth), [i for i, x in enumerate(pool) if x["used"] & both]
            D = {}
            def cast(i):
                if i not in D:
                    x = pool[i]
                    D[i] = L.forecast(f"d{i}", f"d{i}", x["edges"], (0, x["k"]), pair, W)
                return D[i]
            found, mine = [], set()
            for side in (0, 1):
                n = 2 * t + side
                free = sorted((i for i in touch if i not in taken | mine), key=lambda i: tie(seed, "pick", n, i))
                hit = None
                for i in [i for i in free if pool[i]["used"] >= both and any(a not in (None, pool[i]["target"]) for a in cast(i).ans)][:25]:
                    m = next((j for j in free if j != i and opportunity(W, true, cast(i), cast(j))), None)
                    if m is not None:
                        hit = i, m
                        break
                if not hit:
                    log.append(dict(twin=t, side=side, pair=pair, reason="no prior with a menu story that can admit both slots", stories=len(free)))
                    break
                rest = [j for j in free if j not in hit][:3]
                late = sorted((i for i, x in enumerate(shelf) if x["used"] & both and ("s", i) not in taken | mine), key=lambda i: tie(seed, "unscreened", n, i))[:3]
                if len(rest) < 3 or len(late) < 3:
                    log.append(dict(twin=t, side=side, pair=pair, reason=f"too few stories: menu {len(rest)}, unscreened {len(late)}"))
                    break
                mine |= {*hit, *rest, *(("s", i) for i in late)}
                found.append(dict(prior=hit[0], earner=hit[1], menu=[hit[1], *rest], unscreened=late))
            if len(found) == 2:
                break
        else:
            found = []
        if len(found) != 2:
            log.append(dict(twin=t, side=None, pair=None, reason="twin pair dropped"))
            continue
        log.append(dict(twin=t, side=None, pair=pair, reason="taken"))
        taken |= mine
        load_[tuple(sorted(pair))] += 1; load_[pair[0]] += 1; load_[pair[1]] += 1
        plan += [dict(episode=f"e{2 * t + s}", twin=t, pair=pair, domains=dom, truth=truth, **f) for s, f in enumerate(found)]
    lap("episodes")
    # Stress donors, screened on purpose: a separate pool, the first pair in hash order that lets two wrong values through the real gate. Never in a menu or bank.
    spare, t5 = draw(R("stress donors"), 400, SHORT, traced=True)
    spare += [x for i, x in enumerate(pool) if i not in taken]                # and what the main donors left over
    gone, stress_log = set(), []
    for e in plan:
        W, both, n = tuple(product(*e["domains"])), set(e["pair"]), e["episode"]
        true = W.index(e["truth"])
        mine = sorted((i for i, x in enumerate(spare) if x["used"] >= both and i not in gone), key=lambda i: tie(seed, "stress", n, i))      # each wrong value needs two sources, so both stories need both slots
        F = {i: L.forecast(f"d{i}", f"d{i}", spare[i]["edges"], (0, spare[i]["k"]), e["pair"], W) for i in mine}
        hit = next(((i, j) for i in mine for j in mine if i != j and double_fault(W, true, F[i], F[j])), None)
        stress_log.append(dict(episode=n, stories=len(mine), pairs=len(mine) * (len(mine) - 1), pairs_that_pass=sum(bool(double_fault(W, true, F[i], F[j])) for i in mine for j in mine if i < j), taken=bool(hit)))
        e["stress"] = list(hit or ())
        gone |= set(e["stress"])
    lap("stress donors")
    # Siblings: consecutive blocks of one seeded draw. Nobody looks at slots, old answers or gains.
    yes, no = siblings * 3 // 4, siblings - siblings * 3 // 4
    supported, t3 = draw(R("siblings"), yes * len(plan), LENGTHS)
    bare, t4 = draw(R("siblings without an answer"), no * len(plan), LENGTHS, bare=True)
    lap("siblings")
    used, B1 = old.used_wordings(), "<WORK>/"
    earlier = [Path(B1) / f for f in ("brain01/run/e-items.json", "brain012/run/items.json", "brain013/run/items.json", "brain014/run/items.json", "brain015/run/items.json", "brain015/run/natural/items.json", "brain016/run/items.json", "brain016/rehearsal/run/items.json", "brain017/rehearsal/run/items.json", "brain017/run/items.json", "brain018/rehearsal/run/items.json") if (Path(B1) / f).exists()]
    used |= {old.masked(r["text"]) for n in (0, 1) for r in load(f"{B1}brain01/run/dev-part{n}.json")} | {old.masked(r["text"]) for rs in load(B1 + "brain01/run/fg-items.json").values() for r in rs}
    used |= {old.masked(r["text"]) for f in earlier for r in load(f)}
    houses = {frozenset(i.get("people") or i["genders"]) for f in earlier for i in load(f)}
    lap("earlier wordings")
    gen, order = G.Generator(POOL, NAMES, RULES, R("words")), R("person numbers")
    items, gold, answers, clash = [], {}, {}, 0
    def add(n, role, x, tag=None):
        nonlocal clash
        text, true, said, c = write(gen, used, houses, x, order)
        uid = tie(seed, "id", len(items))[:12]
        clash += c
        items.append(dict(id=uid, episode=n, role=role, **text))
        gold[uid] = dict(episode=n, role=role, tag=tag, k=x["k"], answer=x["target"], edges=true)
        if role != "sibling":
            answers[uid] = said
        return uid
    for e in plan:
        n = e["episode"]
        e["prior"] = add(n, "prior", pool[e["prior"]])
        e["menu"] = sorted(add(n, "menu", pool[i], "earner" if i == e["earner"] else "touch") for i in e["menu"])
        e["unscreened"] = sorted(add(n, "unscreened", shelf[i], "unscreened") for i in e["unscreened"])
        e["stress"] = [add(n, "stress", spare[i], "screened for two wrong slots") for i in e["stress"]]
        del e["earner"]
    for m, e in enumerate(plan):
        for x in supported[m * yes:(m + 1) * yes] + bare[m * no:(m + 1) * no]:
            add(e["episode"], "sibling", x)
    lap("words")
    items.sort(key=lambda x: x["id"])
    save(folder / "items.json", [{k: x[k] for k in ("id", "text", "people", "genders", "question")} for x in items])
    save(folder / "episodes.json", [{k: v for k, v in e.items() if k != "truth"} for e in plan])
    save(folder / "siblings.json", [dict(id=x["id"], episode=x["episode"]) for x in items if x["role"] == "sibling"])
    save(folder / "registry.json", {x["id"]: "family-" + tie(seed, "family", x["id"])[:12] for x in items})
    save(sealed / "answers.json", answers)
    save(sealed / "gold.json", dict(stories=gold, truth={e["episode"]: e["truth"] for e in plan}))
    save(sealed / "search.json", dict(log=log, draws=dict(donors=t1, unscreened=t2, siblings=t3, unsupported=t4, stress=t5), stress=stress_log, tree_and_table_disagree=clash, seconds=times))
    print("stories", len(items), "episodes", len(plan), "pairs", [e["pair"] for e in plan][::2], "stress", stress_log, "log", Counter(x["reason"][:40] for x in log), "clash", clash, times)


if __name__ == "__main__":
    main(*sys.argv[1:])
