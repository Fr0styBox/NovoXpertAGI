"""Shared parts of Brain 01.6. No torch, no label. People are always addressed through the stored list `people`."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
BASE, SEALED = HERE.parent, HERE.parent / "sealed"
sys.path[:0] = [str(BASE / "kit"), "<WORK>/brain015/kit", "<WORK>/brain014/kit", "<WORK>/brain014/kit4", "<WORK>/brain012/kit", "<WORK>/brain01/run"]
import common as old
from common import digest, json, load, random, save, sha, time
from itertools import product
from bridge import Bridge, Donor, Forecast, from_trace, transitions, bucket_risk
from trace_nt3 import trace
from trace_link import build_donor
import rivals, choice
K, G, RULES, POOL, NAMES = old.resources()
SEED, EPISODES = 74300016, 8
TYPES = tuple(K.INVERSE_TYPE)


class ledger:
    FILE, CAP = Path("<WORK>/brain016/run/LEDGER.jsonl"), 25 * 60

    def __init__(self, what):
        self.what = what

    def __enter__(self):
        if self.spent() > self.CAP:
            raise SystemExit("Time cap reached")
        self.t, self.c = time.time(), time.process_time()

    def __exit__(self, kind, *rest):
        with open(self.FILE, "a", encoding="utf-8") as h:
            h.write(json.dumps(dict(what=self.what, seconds=round(time.time() - self.t, 1), cpu=round(time.process_time() - self.c, 1), failed=kind is not None)) + "\n")

    @classmethod
    def spent(cls):
        return sum(json.loads(l)["seconds"] for l in cls.FILE.read_text().splitlines()) if cls.FILE.exists() else 0


def partner(key, value=None):
    """The same rule read backwards: (a, b) -> c gives (inv b, inv a) -> inv c."""
    back = K.INVERSE_TYPE[key[1]], K.INVERSE_TYPE[key[0]]
    return back if value is None else (back, K.INVERSE_TYPE[value])


def classes():
    """The table's alias classes, each a tuple of one or two keys, first key canonical."""
    out, done = [], set()
    for key in sorted(RULES):
        if key not in done:
            both = [key] + ([partner(key)] if partner(key) in RULES and partner(key) != key else [])
            if len(both) == 2 and partner(key, RULES[key])[1] != RULES[both[1]]:
                raise SystemExit("The table is not consistent under inversion")
            done |= set(both)
            out.append(tuple(both))
    return out


SLOTS = classes()


def fill(slot, value):
    """The table entries that one hypothetical value of a slot stands for."""
    keys = SLOTS[slot]
    return {keys[0]: value, **({keys[1]: K.INVERSE_TYPE[value]} if len(keys) == 2 else {})}


def partial(pair):
    gone = {k for s in pair for k in SLOTS[s]}
    return {k: v for k, v in RULES.items() if k not in gone}


def table_of(pair, values, base=None):
    """The partial table plus the given {index in the pair: type}."""
    out = dict(partial(pair) if base is None else base)
    for j, v in values.items():
        out.update(fill(pair[j], v))
    return out


def join_index(pair):
    where = {k: j for j, s in enumerate(pair) for k in SLOTS[s]}
    return lambda a, b: where.get((K.LEXICON[a][0], K.LEXICON[b][0]))


def solve(edges, query, table):
    return K.solve(sorted(edges), *query, table)


def donor(uid, root, edges, query, pair, domains, risk=0.0):
    def ops(assignment):
        t = table_of(pair, dict(enumerate(assignment)))
        return (lambda a, b: K.compose(a, b, t)), (lambda es: K.solve(sorted(es), *query, t))
    return build_donor(uid=uid, root=root, edges=edges, query=tuple(query), domains=domains, trace_fn=trace, callbacks=ops, slot_of_join=join_index(pair), risk=risk)


def tie(*x):
    return digest([SEED, *x])
