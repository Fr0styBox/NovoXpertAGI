"""Evaluator: the panel, from true relations only. python -B make16.py"""
from common16 import *
from collections import Counter
import ast

LENGTHS = (3, 3, 3, 4, 4, 4, 5, 5, 6, 7, 8, 8, 9)
ROLES = ("prior", "menu", "bank", "open_index", "rival_index", "open", "exposed", "unaffected", "unsupported")


def chain_edges(people, path):
    words = [G.relation(people[a], people[b]) for a, b in zip(path, path[1:])]
    return [(i, i + 1, w) for i, w in enumerate(words)] + [(i + 1, i, K.inverse_word(w, people[path[i]].gender)) for i, w in enumerate(words)]


def draw(rng, seconds):
    """Paths, one per family: (people, path, words, true end relation or None, slots on the cheapest proofs, slots it cannot do without)."""
    every, out, seen, bare, began = tuple(range(len(SLOTS))), [], set(), 0, time.time()
    slot = join_index(every)
    while time.time() - began < seconds and len(out) < 900:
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


def sayable(w, a, b):
    return bool(POOL.get(f"{w}|{a}") or POOL.get(f"{K.inverse_word(w, a)}|{b}"))


def draw_rich(rng, seconds, most=700):
    """Chains with one or two true shortcut links between their own people, so that short and long proofs compete. True relations only."""
    out, seen, began = [], set(), time.time()
    while time.time() - began < seconds and len(out) < most:
        people = G.build_family(rng, generations=rng.choice((4, 5)))
        graph = G.stated_graph(people)
        for _ in range(25):
            k, path = rng.choice((4, 5, 5, 6, 6, 7, 8)), [rng.randrange(len(people))]
            while len(path) <= k and (free := [o for o, _ in graph[path[-1]] if o not in path]):
                path.append(rng.choice(free))
            if len(path) <= k or (target := G.relation(people[path[0]], people[path[-1]])) is None:
                continue
            edges = chain_edges(people, path)
            words = tuple(e[2] for e in edges[:k])
            spans = [(i, j, w) for i in range(k) for j in range(i + 2, min(k, i + 4) + 1) if (i, j) != (0, k) and (w := G.relation(people[path[i]], people[path[j]])) in K.LEXICON and sayable(w, people[path[i]].gender, people[path[j]].gender)]
            if words in seen or not spans:
                continue
            short = rng.sample(spans, min(len(spans), rng.choice((1, 2))))
            edges = sorted({*edges, *short, *((j, i, K.inverse_word(w, people[path[i]].gender)) for i, j, w in short)})
            if solve(edges, (0, k), RULES)["answer"] != target:
                continue
            seen.add(words)
            out.append(dict(people=people, path=path, words=words, k=k, edges=edges, short=short, target=target))
            break
    return out


class Seen(dict):
    """A rule table that notes whether one of the pair's keys was ever asked for."""
    def get(self, key, default=None):
        self.hit |= key in self.keys_of_pair
        return dict.get(self, key, default)


KNOWN = {}


def rich_solve(i, x, table, tag):
    if (i, tag) not in KNOWN:
        KNOWN[i, tag] = solve(x["edges"], (0, x["k"]), table)
    return KNOWN[i, tag]


def exposed(pair, domains, truth, rich):
    """Same decisions and same order as the frozen version. Work saved: a story whose solve never asks for a key of the pair is the same under every value,
    the true table answers every rich story by construction, and equal solves are kept, also for the mirrored pair."""
    base, out, tag = partial(pair), [], tuple(sorted(pair))
    keys = {k for s in pair for k in SLOTS[s]}
    rival = [(table_of(pair, dict(enumerate(w))), (tag, tuple(sorted(zip(pair, w))))) for w in product(*domains) if w != truth]
    for i in sorted(range(len(rich)), key=lambda i: tie("rich", i)):
        x = rich[i]
        if (i, tag) not in KNOWN:
            seen = Seen(base); seen.hit, seen.keys_of_pair = False, keys
            KNOWN[i, tag] = dict(solve(x["edges"], (0, x["k"]), seen), hit=seen.hit)
        old_ = KNOWN[i, tag]
        if old_["answer"] != x["target"] or not old_["hit"]:
            continue
        zs = [rich_solve(i, x, t, g) for t, g in rival]
        got, old_cost = [z["answer"] for z in zs], old_["cost"]
        gaps = sorted({old_cost - z["cost"] for z in zs if z["answer"] not in (None, x["target"])})
        flips, opens = sum(a not in (None, x["target"]) for a in got), sum(a is None for a in got)
        if flips or opens:
            out.append((not flips, len(out), i, flips, opens, gaps))
            if sum(not o[0] for o in out) >= 12:
                break
    return [(i, f, o, g) for _, _, i, f, o, g in sorted(out)]


def write(gen, used, it):
    """The study's words for one chosen chain, two or more extra sentences, unused wording; shortcut links as sentences of the same templates."""
    gen.chain = lambda length, tries=None: (it["people"], it["path"], list(it["words"]), it["target"] or "son")
    for _ in range(200):
        row = gen.story(it["k"], "x", 0, "distractors")
        if row and it.get("short"):
            who = [x.split(":") for x in row["genders"].split(",")]
            said = [gen.sentence(w, *who[i], *who[j]) for i, j, w in it["short"]]
            if None in said:
                continue
            parts = said + [row["story"]] if gen.rng.random() < .5 else [row["story"]] + said
            row = dict(row, story=" ".join(parts), story_edges=repr(ast.literal_eval(row["story_edges"]) + [(i, j) for i, j, _ in it["short"]]), edge_types=repr(ast.literal_eval(row["edge_types"]) + [w for *_, w in it["short"]]))
        if row and (w := old.masked(row["story"])) not in used:
            used.add(w)
            sexes, edges, ask = old.gold(row, K)
            return dict(text=row["story"], people=list(sexes), genders=sexes, question=ask), edges
    raise SystemExit("No unused wording")


def fill_episode(n, pair, pool, ex, taken, wanted):
    got, why = episode(n, pair, pool, taken, wanted)
    if not got:
        return None, why
    s0, s1 = got.pop("slot0"), got.pop("slot1")
    both = [x for t in zip(s0, s1) for x in t]
    got["open"] = (both + [x for x in s0 + s1 if x not in both])[:4]
    mine = taken | {i for r in ("prior", "menu", "open", "unaffected", "unsupported") for i in got[r]}
    free = lambda what: sorted((i for i in range(len(pool)) if i not in mine), key=lambda i: tie(what, n, i))
    rows = cast(pair, got["domains"], pool)[0]
    got["bank"] = [i for i in free("bank") if i in rows][:3]
    mine |= set(got["bank"])
    base, right = partial(pair), table_of(pair, dict(enumerate(got["truth"])))
    q = lambda i: (0, pool[i]["k"])
    got["open_index"] = [i for i in free("index") if pool[i]["k"] >= 7 and pool[i]["target"] and pool[i]["used"] & set(pair) and solve(pool[i]["edges"], q(i), base)["answer"] is None and solve(pool[i]["edges"], q(i), right)["answer"] == pool[i]["target"]][:4]
    if len(got["bank"]) < 3 or len(got["open_index"]) < 4:
        return None, f"bank {len(got['bank'])} open index {len(got['open_index'])}"
    # Alternate in hash order, so that index and siblings come from one distribution.
    got["rival_index"], got["exposed"] = [("rich", i) for i, *_ in (ex[0], ex[3])], [("rich", i) for i, *_ in (ex[1], ex[2], ex[4], ex[5])]
    got["exposed_effect"] = {i: [f, o, g] for i, f, o, g in ex[:6]}
    return got, None


def main(folder=HERE, sealed=SEALED, twins=EPISODES // 2, seconds=(50, 25), seed=SEED):
    if (folder / "items.json").exists():
        raise SystemExit("Already made")
    pool, rich = __import__("pickle").load(open(BASE / "pools.pkl", "rb"))      # drawn once by prof16.py with the frozen functions and this seed
    pairs = sorted(((a, b) for a in range(len(SLOTS)) for b in range(len(SLOTS)) if a != b), key=lambda p: tie("pair", seed, p))
    usedw, R = old.used_wordings(), "<WORK>/brain01/run/"
    usedw |= {old.masked(r["text"]) for n in (0, 1) for r in load(R + f"dev-part{n}.json")} | {old.masked(r["text"]) for rs in load(R + "fg-items.json").values() for r in rs}
    earlier = [Path("<WORK>") / f for f in ("brain01/run/e-items.json", "brain01/rehearsal/run/e-items.json", "brain012/run/items.json", "brain013/run/items.json", "brain014/run/items.json", "brain014/rehearsal/run/items.json", "brain014/rehearsal-1/run/items.json", "brain014/rehearsal-2/run/items.json", "brain015/run/items.json", "brain015/run/natural/items.json", "brain016/rehearsal/run/items.json")]
    usedw |= {old.masked(r["text"]) for f in earlier if f.exists() for r in load(f)}
    households = {frozenset(i.get("people") or i["genders"]) for f in earlier if f.exists() and "rehearsal" not in str(f) and "e-items" not in str(f) for i in load(f)}
    gen, taken, load_, why, plan, ready, began = G.Generator(POOL, NAMES, RULES, random.Random(f"{seed}/words")), set(), Counter(), [], [], {}, time.time()
    items, checker, gold = [], {}, {}
    for t in range(twins):
        first, found = (0 if t < twins / 2 else 4) + 2 * (t % 2), None      # episode() reads the stratum and the slot of the prior from this number
        for wanted in ((2, 1) if first >= 4 else (1,)):
            for pair in pairs:
                if load_[tuple(sorted(pair))] or max(load_[pair[0]], load_[pair[1]]) >= 2:
                    continue
                if time.time() - began > 230:
                    why.append([t, None, "time limit"])                 # what was found is kept; the missing twin pair is reported
                    break
                if pair not in ready:                          # the cheap condition first: enough exposed stories for both twins
                    ready[pair] = exposed(pair, tuple(domain(s, pool) for s in pair), tuple(RULES[SLOTS[s][0]] for s in pair), rich)
                ex = ready[pair]
                if len(ex) < 12:
                    why.append([t, list(pair), "too few exposed stories"])
                    continue
                a, problem = fill_episode(first, pair, pool, ex[0:12:2], taken, wanted)
                if a:
                    b, problem = fill_episode(first + 1, pair, pool, ex[1:12:2], taken | {i for r in ROLES for i in a[r]}, wanted)
                    if b:
                        found = a, b
                        break
                why.append([t, list(pair), problem])
            if found:
                break
        if not found:
            why.append([t, None, "twin pair dropped"])
            continue
        load_[tuple(sorted(pair))] += 1; load_[pair[0]] += 1; load_[pair[1]] += 1
        for side, got in enumerate(found):
            n = 2 * t + side
            e = f"e{n}"
            taken |= {i for r in ROLES for i in got[r]}
            ids = {}
            for role in ROLES:
                for m, i in enumerate(got[role]):
                    it = rich[i[1]] if isinstance(i, tuple) else pool[i]
                    text, edges = write(gen, usedw, it)
                    uid = ids[i] = tie("id", seed, n, i)[:12]
                    items.append(dict(id=uid, episode=e, role=role, **text))
                    if frozenset(text["people"]) in households:
                        raise SystemExit("A family of an earlier study appears again")
                    households.add(frozenset(text["people"]))
                    index = {x: a for a, x in enumerate(text["people"])}
                    full, q = [(index[a], index[b], w) for a, w, b in edges], [index[x] for x in text["question"]]
                    if solve(full, q, RULES)["answer"] != it["target"]:
                        raise SystemExit("An extra sentence changes the reference answer")
                    gold[uid] = dict(episode=e, role=role, k=it["k"], shortcuts=len(it.get("short", ())), answer=it["target"], edges=edges, words=list(it["words"]))
                    if role in ("exposed", "rival_index"):
                        gold[uid]["rival_completions_that_change_or_open_it"] = got["exposed_effect"][i[1]]
                    if role in ("prior", "menu", "bank"):
                        checker[uid] = it["target"]
            plan.append(dict(episode=e, twin=t, pair=list(got["pair"]), domains=got["domains"], stratum=got["stratum"], truth=got["truth"], wanted=got["wanted"], admitting_on_true_links=dict(zip([ids[i] for i in got["menu"]], got["admitting"])), prior_alive_on_true_links=got["prior_alive"]))
    items.sort(key=lambda x: x["id"])
    pick = lambda *roles: [{k: x[k] for k in ("id", "episode")} for x in items if x["role"] in roles]
    save(folder / "items.json", [{k: x[k] for k in ("id", "text", "people", "genders", "question")} for x in items])
    save(folder / "donors.json", [dict(id=x["id"], episode=x["episode"], given=x["role"] == "prior") for x in items if x["role"] in ("prior", "menu")])
    save(folder / "banks.json", pick("bank")); save(folder / "indexes.json", pick("open_index", "rival_index")); save(folder / "siblings.json", pick("open", "exposed", "unaffected", "unsupported"))      # roles stay sealed
    save(folder / "registry.json", {x["id"]: "family-" + tie("family", seed, x["id"])[:12] for x in items})
    save(folder / "episodes.json", [{k: x[k] for k in ("episode", "twin", "pair", "domains")} for x in plan])
    save(sealed / "receipts.json", {x["id"]: checker[x["id"]] for x in items if x["role"] == "prior"})
    save(sealed / "checker.json", checker); save(sealed / "gold.json", dict(stories=gold, episodes=plan)); save(sealed / "infeasible.json", why)
    print("pool", len(pool), "rich", len(rich), "stories", len(items), Counter(x["role"] for x in items), "twins", [x["pair"] for x in plan][::2], "admitting", [list(x["admitting_on_true_links"].values()) for x in plan], "effects", [g["rival_completions_that_change_or_open_it"] for g in gold.values() if "rival_completions_that_change_or_open_it" in g], "skipped", len(why), Counter(w[2] for w in why).most_common(6), "search", round(time.time() - began, 1))


if __name__ == "__main__":
    with ledger("make the panel"):
        main()
