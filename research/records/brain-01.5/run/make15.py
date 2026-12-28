"""Evaluator: the panel, from true relations only. python -B make15.py"""
from common15 import *
from collections import Counter

LENGTHS = (3, 3, 3, 4, 4, 4, 5, 5, 6, 7)


def chain_edges(people, path):
    words = [G.relation(people[a], people[b]) for a, b in zip(path, path[1:])]
    return [(i, i + 1, w) for i, w in enumerate(words)] + [(i + 1, i, K.inverse_word(w, people[path[i]].gender)) for i, w in enumerate(words)]


def draw(rng, seconds):
    """Paths, one per family: (people, path, words, true end relation or None, slots on the cheapest proofs, slots it cannot do without)."""
    every, out, seen, bare, began = tuple(range(len(SLOTS))), [], set(), 0, time.time()
    slot = join_index(every)
    while time.time() - began < seconds and len(out) < 2500:
        people = G.build_family(rng, generations=rng.choice((4, 5)))
        graph, open_one = G.stated_graph(people), bare < 80 and rng.random() < .12          # a few families give a story without an answer
        for _ in range(25):                                                                 # at most one story per family: the first path that fits
            k, path = rng.choice(LENGTHS), [rng.randrange(len(people))]
            while len(path) <= k and (free := [o for o, _ in graph[path[-1]] if o not in path]):
                path.append(rng.choice(free))
            if len(path) <= k:
                continue
            target = G.relation(people[path[0]], people[path[-1]])
            if (target is None) != open_one:
                continue
            edges = chain_edges(people, path)
            words = tuple(e[2] for e in edges[:k])
            if words in seen:
                continue
            got = solve(edges, (0, k), RULES)
            if got["status"] == "tie" or got["answer"] != target or target is None and got["status"] != "no_path":     # the study's own acceptance rule; no relation and no path is an unsupported story
                continue
            seen.add(words)
            bare += target is None
            used = needs = frozenset()
            if target:
                t = trace(edges, (0, k), lambda a, b: K.compose(a, b, RULES), lambda es: K.solve(sorted(es), 0, k, RULES))
                used = from_trace(t, slot).slots
                needs = frozenset(s for s in used if solve(edges, (0, k), partial((s,)))["answer"] is None)
            out.append(dict(people=people, path=path, words=words, k=k, edges=edges, target=target, used=used, needs=needs))
            break
    return out


LIVE = tuple(sorted({t for k in RULES for t in k}))                 # types that some rule can take further


PLAUSIBLE = {}


def plausible(slot, pool):
    """Wrong values under which most short chains that use the slot still get some answer. A value that never composes further is easy to spot and tells a checker nothing."""
    if slot not in PLAUSIBLE:
        mine, true = [x for x in pool if x["target"] and x["k"] <= 5 and slot in x["used"]][:60], RULES[SLOTS[slot][0]]
        def known(t):
            table = {**partial((slot,)), **fill(slot, t)}
            return sum(solve(x["edges"], (0, x["k"]), table)["answer"] is not None for x in mine)
        PLAUSIBLE[slot] = sorted((t for t in LIVE if t != true), key=lambda t: (-known(t), tie("decoy", slot, t)))[:2]
    return PLAUSIBLE[slot]


def domain(slot, pool):
    """The true type and decoys, all in one hash order. A key that is its own inverse only admits types that are their own inverse."""
    true, key = RULES[SLOTS[slot][0]], SLOTS[slot][0]
    if partner(key) == key:
        values = [t for t in LIVE if K.INVERSE_TYPE[t] == t]
        if true not in values or len(values) != 2:
            raise SystemExit("Unexpected self-inverse slot")
    else:
        values = [true, *plausible(slot, pool)]
    return tuple(sorted(values, key=lambda t: tie("order", slot, t)))


CAST = {}


def cast(pair, domains, pool):
    """Every short chain that touches the pair, with its forecasts on true links under all completions. The gate, no selector."""
    if pair not in CAST:
        both = set(pair)
        rows = {i: donor(str(i), str(i), x["edges"], (0, x["k"]), pair, domains) for i, x in enumerate(pool) if x["target"] and x["k"] <= 5 and x["used"] & both}
        CAST[pair] = rows, Bridge(domains, list(rows.values()))
    return CAST[pair]


def episode(n, pair, pool, taken, wanted):
    """17 stories for one episode, or what is missing. True relations and the admission gate decide what is feasible, never a selector's score or ranking.
    Episodes 0-3 (one-slot prior): the prior touches one slot; at least one menu question can earn a rule; targets 4 and 4.
    Episodes 4-7 (two-slot prior): it touches both; with wanted=2 two menu questions can earn rules for different slots; targets as they come."""
    domains, two, p = tuple(domain(s, pool) for s in pair), n >= 4, n % 2
    truth = tuple(RULES[SLOTS[s][0]] for s in pair)
    free = sorted((i for i in range(len(pool)) if i not in taken), key=lambda i: tie("pick", n, i))
    q, both = lambda i: (0, pool[i]["k"]), set(pair)
    rows, B = cast(pair, domains, pool)
    small = [i for i in free if i in rows]
    touch = lambda i: pool[i]["used"] & both
    says = lambda i: (str(i), pool[i]["target"])
    tells = lambda i: any(f.answer not in (None, pool[i]["target"]) for f in rows[i].predictions)      # a checked answer can rule something out
    worlds = [table_of(pair, dict(enumerate(w))) for w in product(*domains)]
    prior, menu = None, []
    for i in [i for i in small if touch(i) == (both if two else {pair[p]}) and tells(i)][:25]:
        had = set(B.state((says(i),))["rules"])
        earn = {j: set(B.state((says(i), says(j)))["rules"]) - had for j in small if j != i}
        sets = [next((j for j in small if j != i and s in earn[j]), None) for s in (0, 1)]
        good = [j for j in small if j != i and earn[j]]
        if wanted == 2 and None not in sets and len(set(sets)) == 2:
            menu = sets
        elif wanted == 1 and good:
            menu = good[:1]
        else:
            continue
        prior, rest = i, [j for j in small if j != i and j not in menu]
        other = [j for j in rest if touch(j) == {pair[1 - p]}][:0 if two else 1]                       # a question about the slot the prior did not touch
        menu = menu + other + [j for j in rest if j not in other][:4 - len(menu) - len(other)]
        break
    if prior is None or len(menu) < 4:
        return None, "no prior with a menu that can earn " + str(wanted)
    mine = {prior, *menu}

    def fits(j):
        s, other = pair[j], pair[1 - j]
        return [i for i in free if i not in mine and s in pool[i]["needs"] and other not in pool[i]["needs"] and solve(pool[i]["edges"], q(i), partial(pair))["answer"] is None
                and solve(pool[i]["edges"], q(i), table_of(pair, {j: truth[j]}))["answer"] == pool[i]["target"]]
    kinds = [fits(0), fits(1)]
    if two:
        chosen = [i for i in free if i in kinds[0] or i in kinds[1]][:8]
        out = dict(slot0=[i for i in chosen if i in kinds[0]], slot1=[i for i in chosen if i in kinds[1]])
    else:
        out = {f"slot{j}": ([i for i in f if pool[i]["k"] >= 5][:2] + [i for i in f if pool[i]["k"] < 5] + [i for i in f if pool[i]["k"] >= 5][2:])[:4] for j, f in enumerate(kinds)}
    if len(out["slot0"]) + len(out["slot1"]) < 8:
        return None, "too few targets"
    mine |= {*out["slot0"], *out["slot1"]}
    alive = B.state((says(prior),))["alive"]
    same = []
    for i in free:
        if len(same) < 2 and i not in mine and pool[i]["target"] and not pool[i]["needs"] & both and all(solve(pool[i]["edges"], q(i), t)["answer"] == pool[i]["target"] for t in [partial(pair), *worlds]):
            same.append(i)
    bare = [i for i in free if i not in mine and pool[i]["target"] is None]
    under = {i: [w for w, t in enumerate(worlds) if solve(pool[i]["edges"], q(i), t)["answer"]] for i in bare}
    lure = [i for i in bare if set(under[i]) & set(alive)] + [i for i in bare if under[i] and not set(under[i]) & set(alive)]
    if len(same) < 2 or len(bare) < 2:
        return None, "controls missing"
    # For the record only: how many of the four menu questions would admit a rule if every link were read right. It selects nothing.
    obs = (says(prior),)
    had = set(B.state(obs)["rules"])
    out["admitting"] = [sorted(set(B.state(obs + (says(i),))["rules"]) - had) for i in menu]
    out["prior_alive"] = len(alive)
    out["unaffected"] = same
    out["unsupported"] = (lure[:1] + [i for i in bare if i not in lure[:1]])[:2]
    out.update(prior=[prior], menu=menu, lures=len(lure[:1]), lure_survives_prior=bool(lure and set(under[lure[0]]) & set(alive)), pair=pair, domains=domains, truth=truth, stratum="two-slot prior" if two else "one-slot prior", wanted=wanted, prior_slot=None if two else p)
    return out, None


def write(gen, used, it):
    """The study's words for one chosen chain, two or more extra sentences, unused wording."""
    gen.chain = lambda length, tries=None: (it["people"], it["path"], list(it["words"]), it["target"] or "son")
    for _ in range(200):
        row = gen.story(it["k"], "x", 0, "distractors")
        if row and (w := old.masked(row["story"])) not in used:
            used.add(w)
            sexes, edges, ask = old.gold(row, K)
            return dict(text=row["story"], people=list(sexes), genders=sexes, question=ask), edges
    raise SystemExit("No unused wording")


def main(folder=HERE, sealed=SEALED, episodes=EPISODES, seconds=60, seed=SEED):
    if (folder / "items.json").exists():
        raise SystemExit("Already made")
    pool = draw(random.Random(f"{seed}/paths"), seconds)
    pairs = sorted(((a, b) for a in range(len(SLOTS)) for b in range(len(SLOTS)) if a != b), key=lambda p: tie("pair", seed, p))
    usedw, R = old.used_wordings(), "<WORK>/brain01/run/"
    usedw |= {old.masked(r["text"]) for n in (0, 1) for r in load(R + f"dev-part{n}.json")} | {old.masked(r["text"]) for rs in load(R + "fg-items.json").values() for r in rs}
    usedw |= {old.masked(r["text"]) for f in (R + "e-items.json", "<WORK>/brain01/rehearsal/run/e-items.json", "<WORK>/brain012/run/items.json", "<WORK>/brain013/run/items.json", "<WORK>/brain014/run/items.json", "<WORK>/brain014/rehearsal/run/items.json", "<WORK>/brain014/rehearsal-1/run/items.json", "<WORK>/brain014/rehearsal-2/run/items.json") if Path(f).exists() for r in load(f)}
    households = {frozenset(i.get("people") or i["genders"]) for f in ("<WORK>/brain012/run/items.json", "<WORK>/brain013/run/items.json", "<WORK>/brain014/run/items.json") for i in load(f)}
    gen, taken, load_, why = G.Generator(POOL, NAMES, RULES, random.Random(f"{seed}/words")), set(), Counter(), []
    items, checker, gold, plan = [], {}, {}, []
    for n in range(episodes):
        got = None
        for wanted in ((2, 1) if n >= 4 else (1,)):
            for pair in pairs:
                key = tuple(sorted(pair))
                if load_[key] >= 2 or max(load_[pair[0]], load_[pair[1]]) >= 4:
                    continue
                got, problem = episode(n, pair, pool, taken, wanted)
                if got:
                    break
                why.append([n, list(pair), problem])
            if got:
                break
        if not got:
            why.append([n, None, "episode dropped"])
            continue
        load_[key] += 1; load_[pair[0]] += 1; load_[pair[1]] += 1
        e = f"e{n}"
        for role in ("prior", "menu", "slot0", "slot1", "unaffected", "unsupported"):
            for m, i in enumerate(got[role]):
                taken.add(i)
                it = pool[i]
                text, edges = write(gen, usedw, it)
                uid = tie("id", seed, n, i)[:12]
                items.append(dict(id=uid, episode=e, donor=role in ("prior", "menu"), given=role == "prior", **text))
                if frozenset(text["people"]) in households:
                    raise SystemExit("A family of an earlier study appears again")
                households.add(frozenset(text["people"]))
                index = {x: a for a, x in enumerate(text["people"])}
                full = [(index[a], index[b], w) for a, w, b in edges]
                q = [index[x] for x in text["question"]]
                if solve(full, q, RULES)["answer"] != it["target"]:
                    raise SystemExit("An extra sentence changes the reference answer")
                gold[uid] = dict(episode=e, role=role, slots_on_proof=sorted(it["used"]), k=it["k"], answer=it["target"], edges=edges, words=list(it["words"]), lure=role == "unsupported" and m < got["lures"])
                if role in ("prior", "menu"):
                    checker[uid] = it["target"]
        plan.append(dict(episode=e, pair=list(pair), domains=got["domains"], stratum=got["stratum"], rules_the_menu_can_earn_at_least=got["wanted"], admitting_on_true_links=dict(zip([tie("id", seed, n, i)[:12] for i in got["menu"]], got["admitting"])), prior_alive_on_true_links=got["prior_alive"], lure_survives_prior=got["lure_survives_prior"], prior_slot=got["prior_slot"], truth=got["truth"]))
    items.sort(key=lambda x: x["id"])
    # The reader gets the texts, the selectors get donors, the target process gets targets. Roles stay sealed.
    save(folder / "items.json", [{k: x[k] for k in ("id", "text", "people", "genders", "question")} for x in items])
    save(folder / "donors.json", [{k: x[k] for k in ("id", "episode", "given")} for x in items if x["donor"]])
    save(folder / "targets.json", [{k: x[k] for k in ("id", "episode")} for x in items if not x["donor"]])
    save(folder / "registry.json", {x["id"]: "family-" + tie("family", seed, x["id"])[:12] for x in items})      # trusted local provenance: story -> origin
    save(sealed / "receipts.json", {x["id"]: checker[x["id"]] for x in items if x["given"]})
    save(folder / "episodes.json", [{k: x[k] for k in ("episode", "pair", "domains")} for x in plan])       # what a selector may know
    save(sealed / "checker.json", checker); save(sealed / "gold.json", dict(stories=gold, episodes=plan)); save(sealed / "infeasible.json", why)
    print("pool", len(pool), "open", sum(x["target"] is None for x in pool), "stories", len(items), "pairs", [x["pair"] for x in plan], "alive", [x["prior_alive_on_true_links"] for x in plan], "admitting", [list(x["admitting_on_true_links"].values()) for x in plan], "index of the true value", [[d.index(t) for d, t in zip(x["domains"], x["truth"])] for x in plan], "wanted", [x["rules_the_menu_can_earn_at_least"] for x in plan], "skipped", len(why), Counter(w[2] for w in why).most_common(5))


if __name__ == "__main__":
    with ledger("make the panel"):
        main()
