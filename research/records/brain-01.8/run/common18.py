"""Local bindings of Brain 01.8: the private vocabulary, the native solver, folders. No torch, no label."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(HERE), str(BASE / "kit"), "<WORK>/brain017/kit", "<WORK>/brain016/kit", "<WORK>/brain014/kit4", "<WORK>/brain012/kit", "<WORK>/brain01/run"]
import common as old
from common import json, load, random, save, sha, time
import core17
core17.SALT = "brain-018"
from core17 import *
K, G, RULES, POOL, NAMES = old.resources()
from readouts import *
SCORE_ORDER = tuple(K.WORDS)
SEED = "brain-018/panel"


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
    """The question desk of one episode from read links only. more: stories added for the stress lessons. menu: a fixed list of other endpoints instead of a new one."""
    W, pair = tuple(map(tuple, product(*ep["domains"]))), tuple(ep["pair"])
    std = {u: L.forecast(u, registry[u], stories(u)[0], stories(u)[1], pair, W) for u in [ep["prior"], *ep["menu"], *ep["unscreened"], *more]}
    where = {}
    def extend(uid):
        e, q, sex = stories(uid)
        if menu is not None:
            got = [(u, (a, b)) for u, (d, a, b) in sorted(menu.items()) if d == uid]
        else:
            got, total, twins = endpoints(uid, e, sex, q)
            ep.setdefault("searched", {})[uid] = dict(lawful=total, tried=len(got), people_not_distinguishable=twins)
        for u, ab in got:
            where[u] = [uid, *ab]
        return [L.forecast(u, registry[uid], e, ab, pair, W) for u, ab in got]
    d = Desk(W, std, extend)
    d.where = where
    return d
