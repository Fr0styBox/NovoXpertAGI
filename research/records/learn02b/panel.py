"""Make the LEARN02-B material with gold relations only. No reader, no torch, no learned output.

  python -B panel.py make [--design]        matched reversals, controls, targets  -> main/data (design seeds -> test/data)
  python -B panel.py menus [--design]       unselected natural menus              -> .../menus.json
  python -B panel.py freeze
"""
import argparse, itertools, random, time
from collections import Counter, defaultdict
from policy import *
import prepare as P

SEED = dict(main="72225101", design="52225101")
ORDER = [("husband", "daughter"), ("brother", "father"), ("sister", "father"), ("brother", "mother"),        # fixed beforehand
         ("daughter", "aunt"), ("daughter", "sister")]                                                      # reserves
PART_A = [("daughter", "uncle"), ("mother", "sister"), ("granddaughter", "brother"), ("son", "daughter")]
RULES, FAMILIES, PATHS, CANDIDATES, EPISODES, MENU = 4, 700, 300, 150, 300, 4
FROZEN_B = ("PREREG-B.md", "policy.py", "panel.py", "verify_b.py", "read_b.py", "run_b.py", "journal_b.py", "score_b.py")
OTHER = "kinship_text/other-project"


def folder(design):
    return HERE_B / ("test" if design else "main")


HERE_B = Path(__file__).resolve().parent


class Kin:
    def __init__(self):
        self.K, self.G = nt3()
        self.train, self.types, self.rules, _, _ = P.background(self.K)
        self.words = sorted({w for p, r in self.rules.items() for w in (*p, r)})
        self.full = P.as_table(self.rules)

    def draws(self, rng, families, paths):
        """(people, path, relation words, relation of the two ends or None) of random simple paths."""
        for _ in range(families):
            people = self.G.build_family(rng, generations=rng.choice((4, 5)))
            graph = self.G.stated_graph(people)
            for _ in range(paths):
                if path := P.random_path(self.G, rng, people, graph, rng.choice((2, 3, 4, 4))):
                    yield people, path, tuple(self.G.relation(people[a], people[b]) for a, b in zip(path, path[1:])), \
                        self.G.relation(people[path[0]], people[path[-1]])

    def bare(self, people, path):
        return P.chain_edges(self.G, self.K, people, path)

    def said(self, relations, table, ask):
        return P.decide(relations, table, ask)


class Writer:
    """Turns a chosen path into a story in the study's words, with two extra sentences and unseen wording."""
    def __init__(self, kin, rng, used):
        import re
        G, trained = kin.G, {s for r in kin.train for s in P.masked(r["story"])}
        slot = lambda t: P.masked(re.sub(r"\{[AB]\}", "[x]", t))
        pool = {k: v for k, ts in load(NT3 / "data/nt3/template_pools.json")["test"].items()
                if (v := [t for t in ts if not any(s in trained for s in slot(t))])}
        self.kin, self.used = kin, used
        self.g = G.Generator(pool, load(NT3 / "data/nt3/names.json"), kin.types, rng)

    def write(self, people, path, words, target):
        self.g.chain = lambda length, tries=None: (people, path, list(words), target or "son")
        for _ in range(200):
            row = self.g.story(len(words), "x", 0, "distractors")
            if row and P.masked(row["story"]) not in self.used:
                self.used.add(P.masked(row["story"]))
                genders, edges, ask = P.gold(row, self.kin.K)
                return dict(text=row["story"], genders=genders, relations=edges, question=ask, k=len(words), sequence=list(words))


def seen_sequences():
    import ast
    files = {"training": P.CORPORA[:1], "tuning": P.CORPORA[1:2], "evaluation": P.CORPORA[2:]}
    out = {k: {t[:n] for c in cs if (NT3 / c).exists() for r in rows_of(NT3 / c)
               for t in (tuple(ast.literal_eval(r["edge_types"])),) for n in (2, 3, 4, len(t))} for k, cs in files.items()}
    old = [(LEARN01 / r / "data") for r in ("main", "legacy")] + [HERE / "main/data"]
    out["earlier tests"] = {tuple(e[1] for e in g[i["id"]]["edges"][:i["k"]]) for d in old if (d / "gold.json").exists()
                            for g in (load(d / "gold.json"),) for i in load(d / "items.json")}
    return out


def make(design):
    root, began, kin = folder(design), time.time(), Kin()
    if (root / "data/panel.json").exists():
        raise SystemExit("Already made")
    stream = lambda what: random.Random(f"{SEED['design' if design else 'main']}/{what}")
    before = seen_sequences()
    donors, foreign = defaultdict(list), []             # Donor side and target side come from different families.
    known = set()
    for people, path, words, target in kin.draws(stream("donor"), FAMILIES, PATHS):
        if target and words not in known:
            known.add(words)
            edges = kin.bare(people, path)
            got = kin.said(edges, kin.full, ("0", str(len(words))))
            if got == ("answered", target):
                for p in set(zip(words, words[1:])) & set(ORDER):
                    donors[p].append((people, path, words, target, edges))
            elif got[0] == "missing" and len(foreign) < 40:     # open stories about something else, used as distractors only
                foreign.append((people, path, words, target, edges))
    print("donor side", len(known), "sequences", round(time.time() - began), "s", flush=True)
    panel, skipped, used = [], {}, set()
    writer = Writer(kin, stream("words"), used)
    for p in ORDER:
        if len(panel) == RULES:
            break
        table, truth = P.as_table(kin.rules, p), (*p, kin.rules[p])
        pool = sorted(donors[p], key=lambda d: d[2])
        stream("sample/" + name(p)).shuffle(pool)
        chosen = []
        for people, path, words, target, edges in pool[:CANDIDATES] + foreign:
            by = hypotheses(edges_of(edges), table, kin.words, ("0", str(len(words))))
            own = kin.said(edges, kin.full, ("0", str(len(words)))) == ("answered", target)
            if by and (truth in by.get(target, ()) or not own):
                chosen.append(dict(own=own,path=(people, path, words, target), by=by, y=target, says={r: a for a, rs in by.items() for r in rs}))
        item, form = find(chosen, truth), "another form"
        if not item:
            item, form = find(chosen, truth, strict=False), "same form"
        if not item:
            skipped[name(p)] = f"no complete item among {len(chosen)} usable donors"
            continue
        panel.append(dict(pair=list(p), truth=list(truth), item=item, repeated=form))
        panel[-1]["distractor"] = "same rule" if item["D"][0]["own"] else "another matter"
        print(name(p), form, panel[-1]["distractor"], {k: [" ".join(d["path"][2]) for d in v] for k, v in item.items()}, round(time.time() - began), "s", flush=True)
    if len(panel) < RULES:
        raise SystemExit(f"Only {len(panel)} rules are feasible: {skipped}")

    stories, checker, gold, episodes, n = {}, {}, {}, [], itertools.count()
    ids = [f"s{i:03d}" for i in range(400)]
    stream("ids").shuffle(ids)

    def add(drawn, scope, group, rule, donor=False):
        people, path, words, target = drawn
        s = writer.write(people, path, words, target)
        i = ids[next(n)]
        stories[i] = dict(text=s["text"], genders=s["genders"], question=s["question"], scope=scope, k=s["k"])
        gold[i] = dict(relations=s["relations"], target=target, group=group, rule=rule, sequence=s["sequence"],
                       seen_in=sorted(k for k, v in before.items() if tuple(words) in v))
        if donor:
            who = s["question"][:1] + [None] * (len(path) - 2) + s["question"][1:]
            names = list(s["genders"])[:len(path)]              # the people of the chain come first
            checker[i] = dict(answer=target, family={names[a]: {names[b]: kin.G.relation(people[x], people[y])
                              for b, y in enumerate(path) if a != b} for a, x in enumerate(path)})
        return i

    aliases = stream("alias")
    fresh_alias = lambda: "%08x" % aliases.getrandbits(32)
    donor_sequences = {d["path"][2] for q in panel for v in q["item"].values() for d in v}
    for r, q in enumerate(panel):
        part = {k: [add(d["path"], SCOPE, "donor", r, True) for d in v] for k, v in q["item"].items()}
        a, b, x = part["A"][0], part["B"][0], part["D"][0]
        elsewhere = add(q["item"]["A"][0]["path"], OTHER, "donor", r, True)     # the useful donor, but of another project
        for side in ("E1", "E2"):
            for turn, order in enumerate(itertools.permutations((a, b, x))):
                names = sorted(fresh_alias() for _ in order)                     # A has the first ID in half of the orders
                rest = names[1:] if turn % 2 == 0 else names[:-1]
                first = names[0] if turn % 2 == 0 else names[-1]
                aliases.shuffle(rest)
                rest = iter(rest)
                episodes.append(dict(rule=r, kind="reversal", side=side, turn=turn, evidence=part[side],
                                     menu=[[first if i == a else next(rest), i] for i in order], wants=a if side == "E1" else b))
        for kind, evidence, menu in (("solved", [*part["E1"], a], (b, x)), ("ambiguous", part["E1"], (b, x)), ("wrong scope", part["E1"], (elsewhere, b, x))):
            episodes.append(dict(rule=r, kind=kind, side="E1", turn=0, evidence=evidence, menu=[[fresh_alias(), i] for i in menu], wants=None))
        q["stories"] = dict(part, elsewhere=elsewhere)

    # Targets, from other families. Six need the rule (three with an unseen sequence, if there are any).
    want = {r: Counter(fresh=3, need=3, scope=2, reverse=2, noneed=2, trap=2) for r in range(RULES)}
    taken = set(donor_sequences)
    tables = {r: P.as_table(kin.rules, tuple(q["pair"])) for r, q in enumerate(panel)}
    for people, path, words, target in kin.draws(stream("target"), 6 * FAMILIES, PATHS):
        if not any(sum(w.values()) for w in want.values()):
            break
        if words in taken or len(words) < 3:
            continue
        edges, ask = kin.bare(people, path), ("0", str(len(words)))
        full, seen = kin.said(edges, kin.full, ask), any(words in v for v in before.values())
        for r, q in enumerate(panel):
            left, p, pairs = want[r], tuple(q["pair"]), set(zip(words, words[1:]))
            without = kin.said(edges, tables[r], ask)
            if target and full == ("answered", target) != without:
                kinds = (["fresh"] if not seen else []) + ["need", "scope"]
            elif target and full == ("answered", target) and full == without:
                kinds = ["reverse"] if p[::-1] in pairs and p not in pairs else ["noneed"]
            elif target is None and full[0] == "missing" and p in pairs:
                kinds = ["trap"]                                # an answer would be wrong here, and the rule applies inside
            else:
                continue
            if k := next((k for k in kinds if left[k]), None):
                left[k] -= 1
                taken.add(words)
                add((people, path, words, target), OTHER if k == "scope" else SCOPE, "need" if k == "fresh" else k, r)
                break
    short = {name(panel[r]["pair"]): dict(+w) for r, w in want.items() if +w}
    for r, q in enumerate(panel):
        mine = [i for i, g in gold.items() if g["rule"] == r and g["group"] != "donor"]
        stream(f"tasks/{r}").shuffle(mine)
        q["targets"] = mine
        q.pop("item")
    data = root / "data"
    save(data / "stories.json", stories)
    save(data / "checker.json", checker)
    save(data / "gold.json", gold)
    save(data / "panel.json", dict(rules=panel, episodes=episodes, skipped=skipped, short_of_targets=short))
    save(data / "manifest.json", dict(design=design, seed=SEED["design" if design else "main"], stories=len(stories), rules=[name(q["pair"]) for q in panel],
         seconds=round(time.time() - began), sequences={g: dict(Counter(k for v in gold.values() if (v["group"] == "donor") == (g == "donors") for k in v["seen_in"] or ["nowhere"]))
                                                     for g in ("donors", "targets")}))
    print((data / "manifest.json").read_text(), "short", short)


def find(chosen, truth, strict=True):
    """The first complete item in the shuffled order. All conditions use the ranked rule of `believe`.

    strict: the idle question also has another form than everything already checked. Otherwise it may be a new story
    with the same relation sequence as the checked one, which is an easier kind of repeated information."""
    def after(evidence):
        return survivors([(d["by"], d["y"]) for d in evidence], "agree")
    fits = lambda got: got[0] == {truth} and got[1] >= SUPPORT
    usable = [i for i, d in enumerate(chosen) if d["own"]]
    states = [(i,) for i in usable] + list(itertools.combinations(usable, 2))
    open_, seen = [], set()
    for e in states:
        alive, _ = after([chosen[i] for i in e])
        if len(alive) > 1 and truth in alive and frozenset(alive) not in seen:
            seen.add(frozenset(alive))
            score = [separation(d["says"], alive) for d in chosen]
            settle = [fits(after([chosen[i] for i in e] + [d])) for d in chosen]
            open_.append((e, score, settle))
    fallback = None
    good = lambda s, i: s[1][i] > 0 and s[2][i] and i not in s[0]
    idle = lambda s, i: s[1][i] == 0 and not s[2][i] and not (strict and i in s[0])
    for one, two in itertools.combinations(open_, 2):
        for s1, s2 in ((one, two), (two, one)):
            As = [i for i in usable if good(s1, i) and idle(s2, i)]
            Bs = [i for i in usable if good(s2, i) and idle(s1, i)]
            Ds = [i for i in range(len(chosen)) if idle(s1, i) and idle(s2, i) and len(chosen[i]["says"]) > 1 and len(set(chosen[i]["says"].values())) > 1]
            # A second, independent story that settles state 1 as well, for the test of surviving support.
            seconds = {a: next((i for i in usable if i != a and good(s1, i) and
                                fits(after([chosen[j] for j in (*s1[0], a, i)]))), None) for a in As}
            for a in As:
                for b in Bs:
                    for d in Ds:
                        pick = lambda *k: [chosen[i] for i in k]
                        got = dict(E1=pick(*s1[0]), E2=pick(*s2[0]), A=pick(a), B=pick(b), D=pick(d))
                        if seconds[a] is not None and seconds[a] not in (b, d):
                            return dict(got, A2=pick(seconds[a]))
                        fallback = fallback or got
    return fallback         # Without A2 the test of surviving support is not possible for this rule, and that is reported.


def menus(design):
    """Natural episodes. One story is checked, the next four are the menu. Nothing about them is selected.

    "derivable": the full table answers the story, as for part A's donors. "raw": any story whose ends have a word."""
    began, kin, root = time.time(), Kin(), folder(design)
    wanted = [*map(tuple, [q["pair"] for q in load(root / "data/panel.json")["rules"]]), *PART_A]
    tables, full, cache = {p: P.as_table(kin.rules, p) for p in wanted}, kin.full, {}
    out = {name(p): dict(derivable=[], raw=[]) for p in wanted}
    rng = random.Random(("72225103" if not design else "52225103") + "/menus")
    need = EPISODES * (MENU + 1)
    for people, path, words, target in kin.draws(rng, 60 * FAMILIES, PATHS):
        if not target:
            continue
        if words not in cache:
            edges, ask = kin.bare(people, path), ("0", str(len(words)))
            cache[words] = kin.said(edges, full, ask) == ("answered", target), {p: kin.said(edges, tables[p], ask)[0] == "missing" for p in wanted}, edges
        fits, open_, edges = cache[words]
        family = {str(a): {str(b): kin.G.relation(people[x], people[y]) for b, y in enumerate(path) if a != b} for a, x in enumerate(path)} if any(open_.values()) else None
        for p in wanted:
            o = out[name(p)]
            if open_[p]:
                for kind in ("derivable", "raw") if fits else ("raw",):
                    if len(o[kind]) < need:
                        o[kind].append(dict(relations=edges, question=["0", str(len(words))], answer=target, family=family))
        if all(len(o["derivable"]) >= need for o in out.values()) or time.time() - began > 1500:
            break
    counts = {r: {k: len(v) for k, v in o.items()} for r, o in out.items()}
    save(root / "data/menus.json", dict(stories=out, counts=counts, bank=P.bank(kin.G, kin.K, random.Random(rng.random()), 40)))
    print(counts, round(time.time() - began), "s")


def freeze():
    if (HERE_B / "FROZEN.json").exists() or (HERE_B / "main/readings").exists():
        raise SystemExit("Frozen before, or readings exist")
    data = folder(False) / "data"
    save(HERE_B / "FROZEN.json", dict(files={f: sha(HERE_B / f) for f in FROZEN_B}, data={f.name: sha(f) for f in sorted(data.glob("*.json"))},
                                      part_a={f: sha(HERE / f) for f in FROZEN}, time=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    print((HERE_B / "FROZEN.json").read_text())


def check(design):
    if design:
        return
    f = load(HERE_B / "FROZEN.json")
    bad = [k for k, d in f["files"].items() if sha(HERE_B / k) != d] + [k for k, d in f["data"].items() if sha(folder(False) / "data" / k) != d]
    if bad:
        raise SystemExit(f"Changed since the freeze: {bad}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("make", "menus", "freeze"))
    p.add_argument("--design", action="store_true")
    a = p.parse_args()
    if a.command == "freeze":
        freeze()
    else:
        with lock("learn02b " + a.command, not a.design):
            dict(make=make, menus=menus)[a.command](a.design)
