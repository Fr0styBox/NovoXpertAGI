"""Make the stories, the background rules and the checker's record. No reader, no torch.

  python -B prepare.py make --root main                     fresh stories, the primary panel
  python -B prepare.py make --root legacy --legacy          old development stories, same donors
  python -B prepare.py freeze                           hash the design and the data, before any reading
"""
import argparse, ast, json, random, re, time
from collections import Counter
from common import *
from core.orchestration.composition import answer

# None is used by an NT3 panel. Stub panels have their own, so that testing never shows a real story.
REAL_SEEDS = {"scored": 71224001, "donor": 71224002, "order": 71224003}
STUB_SEEDS = {"scored": 61224001, "donor": 61224002, "order": 61224003}
RANKS = (1, 17, 33, 49)       # every sixteenth word rule by training frequency
FULL_SIZES = dict(need_unseen=16, need_seen=6, noneed=12, noanswer=12, donors_need=4, donors_other=8)
TINY_SIZES = dict(need_unseen=3, need_seen=1, noneed=3, noanswer=2, donors_need=2, donors_other=2)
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


def as_table(rules):
    return {p: {r: "rule"} for p, r in rules.items()}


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


def needs(edges, ask, rules, pairs):
    """Rules whose absence changes the application's decision on the gold relations."""
    rows = [(*e, str(i)) for i, e in enumerate(edges)]
    decide = lambda t: (lambda a: (a.status, a.relation))(answer(rows, t, *ask))
    full = decide(as_table(rules))
    return full, [name(p) for p in pairs
                  if decide(as_table({q: r for q, r in rules.items() if q != p})) != full]


def make(root, tiny, stub, legacy):
    began, K, G = time.time(), *nt3()
    SEEDS = STUB_SEEDS if stub else REAL_SEEDS
    sizes, data = TINY_SIZES if tiny else FULL_SIZES, Path(root) / "data"
    if (data / "manifest.json").exists():
        raise SystemExit("Already prepared: " + str(data))
    train, types, rules, ranked, count = background(K)
    withheld = [ranked[r - 1] for r in RANKS]
    corpora = {c: [r["story"] for r in rows_of(NT3 / c)] for c in CORPORA if (NT3 / c).exists()}
    used = {masked(s) for stories in corpora.values() for s in stories}
    trained = {s for r in train for s in masked(r["story"])}
    pools, names = load(NT3 / "data/nt3/template_pools.json"), load(NT3 / "data/nt3/names.json")
    slot = lambda t: masked(re.sub(r"\{[AB]\}", "[x]", t))
    keep = lambda pool, seen: {k: v for k, v in ((k, [t for t in v if all(s in trained for s in slot(t)) == seen])
                                                 for k, v in pools[pool].items()) if v}
    wording = {"unseen": keep("test", False), "seen": keep("train", True)}

    class Family(G.Generator):
        def chain(self, length, tries=None):
            self.last = super().chain(length, tries)
            return self.last

    chains = {tuple(ast.literal_eval(r["edge_types"])) for r in train}
    items, answers, records, refused = [], {}, {}, Counter()

    def fill(group, want, generator, lengths, word, wanted, kind="plain"):
        made = 0
        for _ in range(60000):
            if made == want:
                return
            k = lengths[made % len(lengths)]
            row = generator.story(k, "x", 0, kind)
            if row is None:
                continue
            genders, edges, ask = gold(row, K)
            full, need = needs(edges, ask, rules, withheld)
            if not wanted(full, need, row["target_text"]):
                continue
            if masked(row["story"]) in used:
                refused["wording sequence already exists"] += 1
                continue
            used.add(masked(row["story"]))
            made += 1
            items.append(dict(group=group, text=row["story"], genders=genders, question=ask, k=k, wording=word))
            answers[len(items) - 1] = dict(edges=edges, target=row["target_text"] if kind == "plain" else None, need=need,
                                             chain_in_training=tuple(ast.literal_eval(row["edge_types"])) in chains)
            if group == "donor":
                people, path = generator.last[:2]
                who = list(genders)
                records[len(items) - 1] = {who[i]: {who[j]: G.relation(people[a], people[b])
                                           for j, b in enumerate(path) if a != b} for i, a in enumerate(path)}
        raise SystemExit(f"Could not make {group}")

    rng = random.Random(SEEDS["scored"])
    unseen, seen = (Family(wording[w], names, types, rng) for w in ("unseen", "seen"))
    # The application answers these with the full table; stories where it cannot are not asked to need a rule.
    asks_for = lambda p: lambda full, need, target: name(p) in need and full == ("answered", target)
    if not legacy:
        for p in withheld:
            fill("scored", sizes["need_unseen"], unseen, (2, 3, 4), "unseen", asks_for(p))
            fill("scored", sizes["need_seen"], seen, (2, 3, 4), "seen", asks_for(p))
            print("made", name(p), round(time.time() - began), "s", flush=True)
        fill("scored", sizes["noneed"], unseen, (2, 3, 4), "unseen", lambda full, need, target: not need)
        fill("scored", sizes["noanswer"], unseen, (4,), "unseen", lambda full, need, target: full[0] == "missing", "unanswerable")
    donor = Family(wording["seen"], names, types, random.Random(SEEDS["donor"]))
    for p in withheld:
        fill("donor", sizes["donors_need"], donor, (3, 4), "seen", asks_for(p))
    fill("donor", sizes["donors_other"], donor, (3, 4), "seen", lambda full, need, target: not need)
    if legacy:        # Old development stories, read by the project before. Secondary, never pooled.
        for row in rows_of(NT3 / "data/nt3/panels/dev_t1.csv"):
            if int(row["k"]) > 4:
                continue
            genders, edges, ask = gold(row, K)
            full, need = needs(edges, ask, rules, withheld)
            if need:
                word = "seen" if all(s in trained for s in masked(row["story"])) else "partly_unseen"
                items.append(dict(group="legacy", text=row["story"], genders=genders, question=ask, k=int(row["k"]), wording=word))
                answers[len(items) - 1] = dict(edges=edges, target=row["target_text"], need=need)
    order = list(range(len(items)))
    random.Random(SEEDS["order"]).shuffle(order)       # The name of a story says nothing about its use.
    ident = {old: f"story-{new:04d}" for new, old in enumerate(order)}
    save(data / "items.json", [dict(items[i], id=ident[i]) for i in order])
    save(data / "gold.json", {ident[i]: answers[i] for i in order})
    save(data / "checker.json", {ident[i]: records[i] for i in order if i in records})
    save(data / "rules.json", dict(
        rules=[[*p, r] for p, r in sorted(rules.items())], withheld=[list(p) for p in withheld],
        source=f"NT3 training proof states, data/nt3/train.csv sha256 {sha(NT3 / 'data/nt3/train.csv')[:16]}, "
               "16 type rules spelled out as 64 word rules",
        ranks=RANKS, training_count={name(p): count[p] for p in withheld}, word_rules_in_training=len(ranked)))
    overlap = dict(corpora={c: len(v) for c, v in corpora.items()}, regenerated=dict(refused),
                   fresh_stories_whose_relation_chain_occurs_in_training=[sum(a.get("chain_in_training", False) for a in answers.values()),
                                                                          sum("chain_in_training" in a for a in answers.values())],
                   shared_wording_sequences=sum(masked(i["text"]) in {masked(s) for v in corpora.values() for s in v}
                                                for i in items if i["group"] != "legacy"),
                   sentences_in_training={g + "/" + w: [sum(s in trained for i in items if (i["group"], i["wording"]) == (g, w) for s in masked(i["text"])),
                                          sum(len(masked(i["text"])) for i in items if (i["group"], i["wording"]) == (g, w))]
                                          for g, w in sorted({(i["group"], i["wording"]) for i in items})})
    panels = Counter(f"{i['group']}/{i['wording']}/{'no_answer' if answers[n]['target'] is None else 'needs' if answers[n]['need'] else 'no_need'}"
                     for n, i in enumerate(items))
    per_rule = {name(p): dict(Counter(f"{i['group']}/{i['wording']}" for n, i in enumerate(items) if name(p) in answers[n]["need"]))
                for p in withheld}
    save(data / "manifest.json", dict(stub=stub, tiny=tiny, legacy=legacy, seeds=SEEDS, sizes=sizes, stories=len(items), panels=panels,
         need_per_rule=per_rule, overlap=overlap, data={f: sha(data / f) for f in ("items.json", "gold.json", "checker.json", "rules.json")}))
    print(json.dumps(load(data / "manifest.json"), indent=1), round(time.time() - began), "s")


def freeze():
    if (HERE / "FROZEN.json").exists():
        raise SystemExit("Already frozen")
    if any((HERE / r / "readings").exists() for r in ("main", "legacy")):
        raise SystemExit("Readings exist. A freeze after reading would be worthless")
    save(HERE / "FROZEN.json", dict(files={f: sha(HERE / f) for f in FROZEN}, manifests={r: sha(HERE / r / "data/manifest.json") for r in ("main", "legacy")},
                                    time=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    print((HERE / "FROZEN.json").read_text())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("make", "freeze"))
    p.add_argument("--root", default=str(HERE / "main"))
    p.add_argument("--tiny", action="store_true")
    p.add_argument("--stub", action="store_true", help="Panels for a stub reader. Never mixed with real results")
    p.add_argument("--legacy", action="store_true")
    a = p.parse_args()
    freeze() if a.command == "freeze" else make(a.root, a.tiny, a.stub, a.legacy)
