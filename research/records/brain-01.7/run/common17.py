"""Local bindings of Brain 01.7: the private vocabulary, the native solver, folders. No torch, no label."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(HERE), str(BASE / "kit"), "<WORK>/brain016/kit", "<WORK>/brain014/kit4", "<WORK>/brain012/kit", "<WORK>/brain01/run"]
import common as old
from common import json, load, random, save, sha, time
from core17 import *
K, G, RULES, POOL, NAMES = old.resources()
SEED = "brain-017/panel"


def classes():
    """The eleven alias classes of the table, a key and its mirror image, as in 01.6."""
    out, done = [], set()
    for k in sorted(RULES):
        if k not in done:
            back = K.INVERSE_TYPE[k[1]], K.INVERSE_TYPE[k[0]]
            both = [k] + ([back] if back in RULES and back != k else [])
            if len(both) == 2 and K.INVERSE_TYPE[RULES[k]] != RULES[back]:
                raise SystemExit("The table is not consistent under inversion")
            done |= set(both)
            out.append(tuple(both))
    return out


L = Lang(K.LEXICON, K.INVERSE_TYPE, K.WORD_OF, RULES, classes(), K.solve)


def rows(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def view_of(folder):
    """uid -> (read links, question, sexes by position). Positions follow the sealed renumbering in `people`."""
    read, items = {r["id"]: r for r in rows(folder / "panel.jsonl")}, {i["id"]: i for i in load(folder / "items.json")}
    def one(uid):
        i, p = items[uid], items[uid]["people"]
        return [tuple(x) for x in read[uid]["edges"]], tuple(p.index(x) for x in i["question"]), [i["genders"][x] for x in p]
    return one


def desk_of(ep, stories, registry):
    """The question desk of one episode from read links only."""
    W, pair = tuple(map(tuple, product(*ep["domains"]))), tuple(ep["pair"])
    std = {u: L.forecast(u, registry[u], stories(u)[0], stories(u)[1], pair, W) for u in [ep["prior"], *ep["menu"], *ep["unscreened"]]}
    where = {}
    def extend(uid):
        e, q, sex = stories(uid)
        got, total, twins = endpoints(uid, e, sex, q)
        ep.setdefault("searched", {})[uid] = dict(lawful=total, tried=len(got), people_not_distinguishable=twins)
        for u, ab in got:
            where[u] = [uid, *ab]
        return [L.forecast(u, registry[uid], e, ab, pair, W) for u, ab in got]
    d = Desk(W, std, extend)
    d.where = where
    return d
