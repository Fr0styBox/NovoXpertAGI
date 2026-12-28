"""Portable stand-in for the private module of the same name: vocabulary aliases, the small solver, look-ups. Standard library only.
All other modules in this folder are the files of the run (REPLACED-LINES.json lists every line with a local path).
Some hashes of the run were taken over the private words. Their results are read from the shipped locks and everything around them is recomputed:
lesson ids; which other endpoints of a story were drawn; the hash order of the uniform draw among the recomputed eligible questions."""
import json, os, random, sys, time
sys.dont_write_bytecode = True
from hashlib import sha256
from pathlib import Path
HERE = Path(__file__).resolve().parent
BASE = Path(os.environ.get("B19_DATA", HERE.parent / "data"))
sys.path[:0] = [str(HERE), str(HERE / "kit")]
import core17
core17.SALT = "brain-019"
_tie = core17.tie


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


V = load(BASE / "vocabulary-aliases.json")
FOUND = load(BASE / "look-ups.json")


def tie(*x):
    """The hash of the run. Two uses involve private words and are answered from look-ups.json."""
    if x[0] == "snapshot":
        k = json.dumps([x[1], sorted(map(list, x[2]))])
        return FOUND["snapshots"].get(k) or "not-shipped-" + _tie(*x)
    if x[0] == "uniform19":
        first = FOUND["uniform"].get(json.dumps(list(x[1:4])), [])
        return f"0{first.index(x[4])}" if x[4] in first else "1" + _tie(*x)
    return _tie(*x)


core17.tie = tie
from core17 import *
from readouts import *
import mini_kin


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=1, sort_keys=True), encoding="utf-8")


def sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def rows(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def write_rows(path, items):
    with open(path, "w", encoding="utf-8", newline="\n") as h:
        for x in items:
            h.write(json.dumps(x) + "\n")


two = lambda k: tuple(k.split("+"))
WORDS = {w: tuple(x) for w, x in V["words"].items()}
WORD_OF = {x: w for w, x in WORDS.items()}
RULES = {two(k): v for k, v in V["rules"].items()}
L = Lang(WORDS, V["inverse"], WORD_OF, RULES, [[two(k) for k in s] for s in V["slots"]], mini_kin.make(WORDS, WORD_OF))
L.order = V["order"]
SEED, MAIN, ROUTES, VIEW = "brain-019", "21101-B", ("21101-B", "21101-A", "21101-S", "22307-B"), "23509"


def rebuild(r):
    """A, B and S of one reading from its own claims: [anchor, slot, source, target, word, score, ties]. The stored link lists are only compared with it."""
    best = {}
    for t, s, a, b, w, x, _ in r["claims"]:
        if a != b and x > best.get((a, b), (0.0, None))[0]:
            best[a, b] = x, w
    return sorted((a, b, w) for (a, b), (_, w) in best.items())


def graphs(folder, reader):
    out = {}
    for r in rows(Path(folder) / f"panel-{reader}.jsonl"):
        out[r["id"]] = dict(A=[tuple(e) for e in r["edges"]], B=sorted(anchor_top([tuple(e) for e in r["edges"]], r["evidence"])), S=sorted(tuple(e) for e in r["sharp"]))
        if rebuild(r) != out[r["id"]]["S"]:
            raise SystemExit("S does not follow from the claims: " + r["id"])
    return out


def view_of(folder, route=MAIN):
    reader, readout = route.split("-")
    g, items = graphs(folder, reader), {i["id"]: i for i in load(Path(folder) / "items.json")}
    def one(uid):
        i, p = items[uid], items[uid]["people"]
        return g[uid][readout], tuple(p.index(x) for x in i["question"]), [i["genders"][x] for x in p]
    return one


def endpoints(uid, edges, sexes, query, most=24):
    """The drawn endpoints of this story, checked for lawfulness here: connected, no direct link, not the standard question, both people distinguishable.
    The hash that ordered the lawful ones contains private words; the count of lawful ones is recomputed."""
    c, near = core17.signatures(edges, sexes, query), {}
    for a, b, _ in edges:
        near.setdefault(a, set()).add(b); near.setdefault(b, set()).add(a)
    def reach(a):
        seen, stack = {a}, [a]
        while stack:
            for y in near.get(stack.pop(), ()):
                if y not in seen:
                    seen.add(y); stack.append(y)
        return seen
    single = [p for p in near if sum(c[q] == c[p] for q in c) == 1]
    lawful = {(a, b) for a in single for b in reach(a) if b in single and a != b and b not in near[a] and {a, b} != set(query)}
    graph = json.dumps(sorted(map(list, edges)))
    got = next((x["drawn"] for x in FOUND["endpoints"][uid] if x["graph"] == sha256(graph.encode()).hexdigest()[:16]), None)
    if got is None:                                                       # other numbers for the people (check19.py numbers): follow the links back to the shipped graph
        e0, q0, sex0 = SHIPPED(uid)
        old, back = core17.signatures(e0, sex0, q0), {s: p for p, s in c.items()}
        if sorted(old.values()) == sorted(c.values()):
            h = sha256(json.dumps(sorted(map(list, e0))).encode()).hexdigest()[:16]
            got = next(([[u, (back[old[a]], back[old[b]])] for u, (a, b) in x["drawn"]] for x in FOUND["endpoints"][uid] if x["graph"] == h), None)
    if got is None or not {tuple(ab) for _, ab in got} <= lawful or len(got) != min(most, len(lawful)):
        raise SystemExit("Drawn endpoints are not lawful: " + uid)
    return [(u, tuple(ab)) for u, ab in got], len(lawful), len(near) - len(single)


def forecast(uid, root, edges, query, pair, W):
    w = Watch(L.partial(pair), {k for s in pair for k in L.slots[s]})
    z = L.solve(edges, query, w)
    return L.forecast(uid, root, edges, query, pair, W) if w.hit else Donor(uid, root, (z["answer"],) * len(W), (frozenset(),) * len(W))


def reciprocal(edges, sexes):
    return sorted(views(edges, dict(enumerate(sexes)), dict(words=L.words, inverse=L.inverse))[1])


def tables_of(pair, W):
    rest = L.partial(pair)
    return [L.table(pair, dict(enumerate(w)), rest) for w in W]


KEPT_VIEW = {}


def SHIPPED(uid):
    if not KEPT_VIEW:
        KEPT_VIEW["one"] = view_of(BASE)
    return KEPT_VIEW["one"](uid)
