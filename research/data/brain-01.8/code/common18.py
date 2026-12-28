"""Portable stand-in for the private module of the same name: vocabulary aliases, the small solver, and three look-ups. Standard library only.
All other modules in this folder are the files of the run (REPLACED-LINES.json lists the few lines with a local path).
Look-ups: two hashes of the run were taken over the private words, so their results are read from the data: lesson ids, and which 24 other endpoints of a story were lawful
candidates. `endpoints()` itself is exercised by the fixture test_renumbered_people."""
import json, os, random, sys, time
sys.dont_write_bytecode = True
from hashlib import sha256
from pathlib import Path
HERE = Path(__file__).resolve().parent
BASE = Path(os.environ.get("B18_DATA", HERE.parent / "data"))
sys.path[:0] = [str(HERE), str(HERE / "kit")]
import core17
core17.SALT = "brain-018"
from core17 import *
from readouts import *
import mini_kin


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=1, sort_keys=True), encoding="utf-8")


def sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def rows(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


V = load(BASE / "vocabulary-aliases.json")
two = lambda k: tuple(k.split("+"))
WORDS = {w: tuple(x) for w, x in V["words"].items()}
WORD_OF = {x: w for w, x in WORDS.items()}
RULES = {two(k): v for k, v in V["rules"].items()}
L = Lang(WORDS, V["inverse"], WORD_OF, RULES, [[two(k) for k in s] for s in V["slots"]], mini_kin.make(WORDS, WORD_OF))
L.order = V["order"]
SCORE_ORDER = tuple(V["score_order"])
LOCKED = load(BASE / "locked.json") if (BASE / "locked.json").exists() else dict(episodes={}, stress={})
SHIPPED = LOCKED["episodes"]
IDS = {(n, json.dumps(sorted(s["receipts"]))): s["id"] for part in ("episodes", "stress") for n, e in LOCKED[part].items() for s in e["snapshots"].values()}
_tie = core17.tie


def tie(*x):
    return IDS[x[1], json.dumps(sorted(map(list, x[2])))] if x and x[0] == "snapshot" else _tie(*x)


def view_of(folder):
    read, items = {r["id"]: r for r in rows(Path(folder) / "panel.jsonl")}, {i["id"]: i for i in load(Path(folder) / "items.json")}
    def one(uid):
        i, p = items[uid], items[uid]["people"]
        return [tuple(x) for x in read[uid]["edges"]], tuple(p.index(x) for x in i["question"]), [i["genders"][x] for x in p]
    return one


def readings(folder):
    """uid -> Story for the readout arms. The joint graphs come from the stored scores of the same reading."""
    read, view, kept = {r["id"]: r for r in rows(folder / "panel.jsonl")}, view_of(folder), {}
    def one(uid):
        if uid not in kept:
            r, (e, q, sex) = read[uid], view(uid)
            J = [joint(r["scores"], SCORE_ORDER, L.words, L.inverse, sex, t) for t in (True, False)]
            kept[uid] = Story(e, r["evidence"], q, sex, *J, [tuple(x) for x in r["sharp"]])
        return kept[uid]
    return one


def desk_of(ep, stories, registry, more=(), menu=None):
    W, pair, seen = tuple(map(tuple, product(*ep["domains"]))), tuple(ep["pair"]), SHIPPED[ep["episode"]]["seen"]
    lawful = {**LOCKED["stress"].get(ep["episode"], {}).get("where", {}), **seen["where"]}       # some stories were opened only by the stress search
    std, where = {u: L.forecast(u, registry[u], stories(u)[0], stories(u)[1], pair, W) for u in [ep["prior"], *ep["menu"], *ep["unscreened"], *more]}, {}
    # The shipped people carry the numbering of the run. Another numbering (the invariance check) is followed through the links.
    def extend(uid):
        e, q, sex = stories(uid)
        e0, q0, sex0 = view_of(BASE)(uid)
        to = core17.signatures(e, sex, q)
        back = {s: p for p, s in to.items()}
        old = core17.signatures(e0, sex0, q0)
        got = [(u, (back[old[a]], back[old[b]])) for u, (d, a, b) in sorted(lawful.items()) if d == uid]
        if uid in seen["searched"]:
            ep.setdefault("searched", {})[uid] = seen["searched"][uid]
        for u, ab in got:
            where[u] = [uid, *ab]
        return [L.forecast(u, registry[uid], e, ab, pair, W) for u, ab in got]
    d = Desk(W, std, extend)
    d.where = where
    return d
