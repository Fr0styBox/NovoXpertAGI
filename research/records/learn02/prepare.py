"""Make the stories, the background rules, the checker's record and the harm bank. No reader, no torch.

  python -B prepare.py make [--seconds 90]              the panel, restartable, repeat until "left 0"
  python -B prepare.py make --root DIR --stub perfect|misread [--tiny]       other seeds, for tests
  python -B prepare.py freeze                           hash the design and the data, before any reading
"""
import argparse, ast, pickle, random, re, time
from collections import Counter
from common import *
from core.orchestration.composition import answer
from eliminate import hypotheses

# None is used by an NT3 panel or by LEARN01. Stub panels have their own.
REAL_SEEDS = dict(scored=72225001, donor=72225002, order=72225003, trap=72225004, bank=72225005)
STUB_SEEDS = dict(scored=62225001, donor=62225012, order=62225003, trap=62225004, bank=62225005)
# Word rules by training frequency. Rank 57 was asked for and cannot be tested, see PREREG.md.
RANKS, SEEN_RULE = (9, 25, 41, 50), ("son", "grandfather")
K_STEPS, KIND = 4, "distractors"
FULL = dict(need=20, fresh=10, noneed=10, trap=6, donors_need=3, donors_max=400, families=60)
TINY = dict(need=4, fresh=2, noneed=3, trap=2, donors_need=2, donors_max=400, families=8)
CORPORA = ["data/nt3/train.csv", "data/nt3/validation.csv", *(f"data/nt3/panels/{p}.csv" for p in
           ("dev_t1", "dev_t4", "t1", "t2", "t3", "t4", "t5")),
           *(f"data/{d}/{s}.csv" for d in ("gen_train234_test2to10", "gen_train23_test2to10")
             for s in ("train", "validation", "test"))]
SPLIT = re.compile(r"(?<=[.!?])\s+")


def masked(text):
    """The sentences of a story, lower case, every name replaced: the study's own template key."""
    text = re.sub(r"\[[^\]]+\]", "X", text.lower())
    return tuple(s.strip() for s in SPLIT.split(text) if s.strip())


def background(K):
    """The composition table of the NT3 study, spelled out for words, and word-rule frequencies."""
    train = rows_of(NT3 / "data/nt3/train.csv")
    types = K.derive_type_rules(r["proof_state"] for r in train)
    words = lambda t: [w for w, (kind, _) in K.LEXICON.items() if kind == t]
    table = {(a, b): K.WORD_OF[(res, K.LEXICON[b][1])]
             for (x, y), res in types.items() for a in words(x) for b in words(y)}
    count = Counter()
    for r in train:
        for step in ast.literal_eval(r["proof_state"]):
            for body in step.values():
                count[(K.normalise(body[0][1]), K.normalise(body[1][1]))] += 1
    ranked = sorted(count, key=lambda p: (-count[p], p))
    return train, types, table, ranked, count


def as_table(rules, without=None):
    return {p: {r: "rule"} for p, r in rules.items() if p != without}


def gold(row, K):
    """Names, gold relations in both directions (as the reader is trained to give them), question."""
    people, genders = zip(*(x.split(":") for x in row["genders"].split(",")))
    edges = {}
    stated = list(zip(ast.literal_eval(row["story_edges"]), ast.literal_eval(row["edge_types"])))
    for (a, b), w in stated:
        edges[a, b] = K.normalise(w)
    for (a, b), w in stated:
        edges.setdefault((b, a), K.inverse_word(K.normalise(w), genders[a]))
    h, t = ast.literal_eval(row["query_edge"])
    return dict(zip(people, genders)), [[people[a], w, people[b]] for (a, b), w in edges.items()], [people[h], people[t]]


def decide(edges, table, ask):
    a = answer([(*e, str(i)) for i, e in enumerate(edges)], table, *ask)
    return a.status, a.relation


def chain_edges(G, K, people, path):
    """Both directions of each step of a path, as the bank stores them: people are positions 0..k."""
    words = [G.relation(people[a], people[b]) for a, b in zip(path, path[1:])]
    return [[str(i), w, str(i + 1)] for i, w in enumerate(words)] + [
        [str(i + 1), K.inverse_word(w, people[path[i]].gender), str(i)] for i, w in enumerate(words)]


def random_path(G, rng, people, graph, k):
    for _ in range(200):
        node = rng.randrange(len(people))
        path = [node]
        while len(path) <= k and (free := [o for o, _ in graph[path[-1]] if o not in path]):
            path.append(rng.choice(free))
        if len(path) == k + 1:
            return path


def bank(G, K, rng, families):
    """What the generator's trees say, never shown to a graph: every pair of steps, and 50 chains per family."""
    pairs, chains = {}, []
    for _ in range(families):
        people = G.build_family(rng, generations=rng.choice((4, 5)))
        graph = G.stated_graph(people)
        steps = {a.id: [(b.id, w) for b in people if (w := G.relation(a, b))] for a in people}
        for a in steps:
            for b, first in steps[a]:
                for c, second in steps[b]:
                    if c != a:
                        pairs.setdefault(first + "+" + second, Counter())[G.relation(people[a], people[c]) or "no word"] += 1
        for n in range(50):
            if path := random_path(G, rng, people, graph, 2 + n % 3):
                chains.append([chain_edges(G, K, people, path), G.relation(people[path[0]], people[path[-1]])])
    return dict(pairs=pairs, chains=chains, families=families)


def make(root, tiny, stub, seconds):
    began, (K, G) = time.time(), nt3()
    seeds, sizes, data = STUB_SEEDS if stub else REAL_SEEDS, TINY if tiny else FULL, Path(root) / "data"
    if (data / "manifest.json").exists():
        raise SystemExit("Already prepared: " + str(data))
    train, types, rules, ranked, count = background(K)
    withheld = [*(ranked[r - 1] for r in RANKS), SEEN_RULE]
    vocabulary = sorted({w for p, r in rules.items() for w in (*p, r)})
    corpora = {c: [r["story"] for r in rows_of(NT3 / c)] for c in CORPORA if (NT3 / c).exists()}
    corpora["LEARN01"] = [i["text"] for r in ("main", "legacy") for i in load(LEARN01 / r / "data/items.json")]
    used = {masked(s) for stories in corpora.values() for s in stories}
    trained = {s for r in train for s in masked(r["story"])}
    # Relation sequences by where they were used before. Longer stories also count with their first four steps.
    sequences = lambda rows: {t[:K_STEPS] for t in (tuple(ast.literal_eval(r["edge_types"])) for r in rows)}
    chains = {tuple(ast.literal_eval(r["edge_types"])) for r in train}
    before = dict(training=sequences(train), tuning=sequences(rows_of(NT3 / CORPORA[1])),
                  evaluation=set().union(*(sequences(rows_of(NT3 / c)) for c in CORPORA[2:] if (NT3 / c).exists())))
    for r in ("main", "legacy"):
        old = load(LEARN01 / r / "data/gold.json")
        before["evaluation"] |= {tuple(e[1] for e in old[i["id"]]["edges"][:i["k"]]) for i in load(LEARN01 / r / "data/items.json")}
    seen_before = set().union(*before.values())
    slot = lambda t: masked(re.sub(r"\{[AB]\}", "[x]", t))
    pool = {k: v for k, ts in load(NT3 / "data/nt3/template_pools.json")["test"].items()
            if (v := [t for t in ts if not any(s in trained for s in slot(t))])}
    names, partial = load(NT3 / "data/nt3/names.json"), data / "partial.pickle"
    # Finished stages are kept. Each stage has its own random stream, so a restart changes nothing.
    items, answers, records, finished = pickle.loads(partial.read_bytes()) if partial.exists() else ([], {}, {}, [])
    used |= {masked(i["text"]) for i in items}
    stream = lambda part, stage: random.Random(f"{seeds[part]}/{stage}")

    class Family(G.Generator):
        def chain(self, length, tries=None):
            self.last = super().chain(length, tries)
            return self.last

    class Direct(Family):
        """Paths drawn straight from a family, tested on their bare relations before a story is written. Used where
        the wanted chain is rare. The written story is tested again, with its extra sentences, by `wanted`."""
        accept, limit = None, None
        def chain(self, length, tries=None):
            while True:
                self.turn = getattr(self, "turn", -1) + 1
                if self.limit and self.turn >= self.limit:
                    raise StopIteration
                if self.turn % 300 == 0:                    # One family serves 300 draws.
                    self.family = G.build_family(self.rng, generations=self.rng.choice((4, 5)))
                    self.graph = G.stated_graph(self.family)
                people, path = self.family, random_path(G, self.rng, self.family, self.graph, length)
                if not path:
                    continue
                words = [G.relation(people[a], people[b]) for a, b in zip(path, path[1:])]
                target = G.relation(people[path[0]], people[path[-1]])
                if self.accept(tuple(words), target, chain_edges(G, K, people, path)):
                    self.last = people, path, words, target or "son"     # "son" fills a label slot of a trap and is dropped.
                    return self.last

    def direct(rng, accept):
        made = Direct(pool, names, types, rng)
        made.accept = accept
        return made

    def add(group, generator, wanted):
        """One more story of this group, or None when the next draw is not wanted."""
        row = generator.story(K_STEPS, "x", 0, KIND)
        if row is None or masked(row["story"]) in used:
            return None
        genders, edges, ask = gold(row, K)
        target = None if group == "trap" else row["target_text"]
        sequence = tuple(e[1] for e in edges[:K_STEPS])
        if group != "donor" and sequence in donor_sequences():
            return None                                     # No scored story repeats a donor's directed relation sequence.
        full = decide(edges, as_table(rules), ask)
        need = [name(p) for p in withheld if decide(edges, as_table(rules, p), ask) != full]
        if not wanted(full, need, target, edges, ask):
            return None
        used.add(masked(row["story"]))
        n = len(items)
        items.append(dict(group=group, text=row["story"], genders=genders, question=ask, k=K_STEPS))
        answers[n] = dict(edges=edges, target=target, need=need, seen_in=sorted(k for k, v in before.items() if sequence in v), chain_in_training=tuple(ast.literal_eval(row["edge_types"])[:K_STEPS]) in chains)
        if group == "donor":                                # The family record covers the people of the chain.
            people, path = generator.last[:2]
            who = list(genders)
            records[n] = dict(answer=target, family={who[i]: {who[j]: G.relation(people[a], people[b])
                              for j, b in enumerate(path) if a != b} for i, a in enumerate(path)})
        return n

    def donor_sequences():
        return {tuple(e[1] for e in answers[n]["edges"][:K_STEPS]) for n in records}

    def fill(group, want, generator, wanted):
        made = 0
        while made < want:
            made += add(group, generator, wanted) is not None

    def donors():
        """A natural stream. Nothing is chosen, only the length waits for the rarest rule."""
        donor, tally = Family(pool, names, types, stream("donor", "")), Counter()
        for drawn in range(1, sizes["donors_max"] + 1):
            while (n := add("donor", donor, lambda *a: True)) is None:
                pass
            tally.update(answers[n]["need"])
            if min(tally[name(p)] for p in withheld) >= sizes["donors_need"]:
                return
        if min(tally[name(p)] for p in withheld) < 2:
            raise SystemExit(f"A withheld rule cannot be tested, fewer than two of {drawn} donors need it: {dict(tally)}. See PREREG.md")

    def needing(p):
        useful = lambda full, need, target, *_: name(p) in need and full == ("answered", target)
        ask, table, whole = ("0", str(K_STEPS)), as_table(rules, p), as_table(rules)
        needs = lambda words, target, edges: target and decide(edges, whole, ask) == ("answered", target) != decide(edges, table, ask)
        rare = direct(stream("scored", "fresh " + name(p)), lambda words, *rest: words not in seen_before and needs(words, *rest))
        rare.limit, first = 20000, len(items)               # Unseen sequences can be rare. The rest is filled from the natural stream.
        try:
            fill("need", sizes["fresh"], rare, useful)
        except StopIteration:
            print("only", len(items) - first, "unseen sequences for", name(p))
        fill("need", sizes["need"] - (len(items) - first), direct(stream("scored", name(p)), needs), useful)

    def others():
        fill("noneed", sizes["noneed"], Family(pool, names, types, stream("scored", "none")), lambda full, need, *_: not need)

    def traps(p):
        """Stories where a wrong rule would answer that explains some donor as well as the right one does.

        The donors that show which wrong rules are plausible come from the trap seed. They are not in the test.
        """
        seen, confusable, table, whole, ask = 0, Counter(), as_table(rules, p), as_table(rules), ("0", str(K_STEPS))
        plain = direct(stream("trap", "look " + name(p)), lambda words, target, edges: target and
                       decide(edges, whole, ask) == ("answered", target) != decide(edges, table, ask))
        while seen < 6:
            people, path, _, target = plain.chain(K_STEPS)
            found = hypotheses([(*e, "r") for e in chain_edges(G, K, people, path)], table, vocabulary, ("0", str(K_STEPS)))
            if found:
                seen += 1
                confusable.update(h for h in found.get(target, ()) if h[:2] != p)
        wrong, made = [h for h, _ in sorted(confusable.items(), key=lambda x: (-x[1], x[0]))], []

        def bites(full, need, target, edges, ask):
            hit = full[0] == "missing" and not need and [h for h in wrong if decide(edges, {**table, h[:2]: {h[2]: "wrong"}}, ask)[0] == "answered"]
            made.append(hit)
            return bool(hit)
        source = direct(stream("trap", name(p)), lambda words, target, edges: target is None and
                        decide(edges, whole, ask)[0] == "missing" and
                        any(decide(edges, {**table, h[:2]: {h[2]: "wrong"}}, ask)[0] == "answered" for h in wrong))
        for _ in range(sizes["trap"]):
            fill("trap", 1, source, bites)
            answers[len(items) - 1]["trap_for"] = [name(p), made[-1]]

    stages = [("donors", donors), *(("need " + name(p), lambda p=p: needing(p)) for p in withheld), ("others", others),
              *(("traps " + name(p), lambda p=p: traps(p)) for p in withheld)]
    for label, stage in stages:
        if label in finished:
            continue
        if time.time() - began > seconds:
            print("left", len(stages) - len(finished))
            return
        stage()
        finished.append(label)
        data.mkdir(parents=True, exist_ok=True)
        part = partial.with_suffix(".part")
        part.write_bytes(pickle.dumps((items, answers, records, finished)))
        os.replace(part, partial)
        print(label, len(items), "stories", round(time.time() - began), "s", flush=True)
    tally, tried = Counter(p for n in records for p in answers[n]["need"]), len(records)

    order = [n for n in range(len(items)) if n not in records]
    random.Random(seeds["order"]).shuffle(order)
    order = list(records) + order                           # Donors keep the order in which they were drawn.
    ident = {old: f"story-{new:04d}" for new, old in enumerate(order)}
    save(data / "items.json", [dict(items[n], id=ident[n], group="donor" if n in records else "scored") for n in order])
    save(data / "gold.json", {ident[n]: dict(answers[n], group=items[n]["group"]) for n in order})
    save(data / "checker.json", {ident[n]: r for n, r in records.items()})
    save(data / "bank.json", bank(G, K, random.Random(seeds["bank"]), sizes["families"]))
    save(data / "rules.json", dict(
        rules=[[*p, r] for p, r in sorted(rules.items())], withheld=[list(p) for p in withheld], primary=[name(p) for p in withheld[:4]],
        source=f"NT3 training proof states, data/nt3/train.csv sha256 {sha(NT3 / 'data/nt3/train.csv')[:16]}, "
               "16 type rules spelled out as 64 word rules",
        ranks={name(p): ranked.index(p) + 1 for p in withheld}, training_count={name(p): count[p] for p in withheld}))
    scored_answers = [answers[n] for n in order if n not in records]
    save(data / "manifest.json", dict(
        stub=stub, tiny=tiny, seeds=seeds, sizes=sizes, stories=len(items), donors=tried, scored=len(scored_answers),
        donors_that_need=dict(tally), scored_that_need=dict(Counter(p for a in scored_answers for p in a["need"])),
        no_word=sum(a["target"] is None for a in scored_answers), bank_chains=len(load(data / "bank.json")["chains"]),
        relation_chain_occurs_in_training=sum(a["chain_in_training"] for a in answers.values()),
        sequence_seen_before={g: dict(Counter(k for n in who for k in (answers[n]["seen_in"] or ["nowhere"]))) for g, who in
                              (("donors", list(records)), ("scored", [n for n in order if n not in records]))},
        scored_sequences_among_donors=sum(tuple(e[1] for e in answers[n]["edges"][:K_STEPS]) in donor_sequences() for n in order if n not in records),
        sentences_in_training=sum(s in trained for i in items for s in masked(i["text"])),
        wording_shared_with=list(corpora), wording_shared=0,
        data={f: sha(data / f) for f in ("items.json", "gold.json", "checker.json", "rules.json", "bank.json")}))
    partial.unlink()
    print(json.dumps(load(data / "manifest.json"), indent=1), round(time.time() - began), "s\nleft 0")


def freeze():
    if (HERE / "FROZEN.json").exists():
        raise SystemExit("Already frozen")
    if (HERE / "main/readings").exists():
        raise SystemExit("Readings exist. A freeze after reading would be worthless")
    save(HERE / "FROZEN.json", dict(files={f: sha(HERE / f) for f in FROZEN}, manifest=sha(HERE / "main/data/manifest.json"),
                                    time=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    print((HERE / "FROZEN.json").read_text())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("make", "freeze"))
    p.add_argument("--root", default=str(HERE / "main"))
    p.add_argument("--tiny", action="store_true")
    p.add_argument("--seconds", type=float, default=90)
    p.add_argument("--stub", choices=("perfect", "misread"), help="Panels for stub readers. Never mixed with real results")
    a = p.parse_args()
    if a.command == "freeze":
        freeze()
    else:
        if bool(a.stub) == (Path(a.root).resolve() == HERE / "main"):
            raise SystemExit("main is for the real panel, every other folder for stubs")
        with lock("learn02 make", not a.stub):
            make(a.root, a.tiny, a.stub or False, a.seconds)
