"""Small testable selectors. No answers, gold fields, solver truth or story metadata.

The caller groups exact inverse equivalents before selection, generates
opaque tie IDs independently of truth and freezes one pool per arm and
stratum. All plans are made before the first independent check.
"""
from dataclasses import dataclass
from math import isfinite
from hashlib import sha256


@dataclass(frozen=True)
class Claim:
    uid: str          # opaque per-story canonical fact ID, common across arms
    margin: float     # smaller means less confident
    inverse_alert: bool
    no_text_support: bool  # no shared sentence or no matching type in any shared sentence


def _tie(uid, salt):
    return sha256((salt+"|"+uid).encode()).digest()


def _validate(pool):
    if any(type(c) is not Claim or not isinstance(c.uid, str) or not c.uid.strip()
           or type(c.margin) not in (int,float) or not isfinite(c.margin) or c.margin < 0
           or type(c.inverse_alert) is not bool or type(c.no_text_support) is not bool
           for c in pool):
        raise ValueError("invalid visible claim")
    if len({c.uid for c in pool}) != len(pool):
        raise ValueError("duplicate canonical question")


def bucket(c):
    return int(c.inverse_alert)*2 + int(c.no_text_support)


def learn(rows):
    """Optional history-only rates from a complete, disjoint verified donor pool.

    Each row is (Claim, known_false_bool). This function belongs in the
    historical verifier, never in the process that sees fresh decisions.
    """
    rows = list(rows)
    if not rows or any(type(y) is not bool for _,y in rows):
        raise ValueError("missing historical binding verdicts")
    _validate([c for c,_ in rows])
    prior = (sum(int(y) for _,y in rows)+1)/(len(rows)+2)
    table=[]
    for i in range(4):
        group=[int(y) for c,y in rows if bucket(c)==i]
        table.append((sum(group)+10*prior)/(len(group)+10))
    return tuple(table)


def plan(pool, arm, limit, *, rates=None, salt="brain-01.2-fixed"):
    """Return an ordered tuple of opaque IDs. All smaller budgets share a prefix."""
    pool = list(pool)
    _validate(pool)
    if type(limit) is not int or not 0 <= limit <= len(pool):
        raise ValueError("unmatched question budget")
    if arm not in ("A","B","M","Random","H","L"):
        raise ValueError("unknown arm")
    if arm == "L" and (type(rates) is not tuple or len(rates)!=4 or
                       not all(type(v) in (int,float) and isfinite(v) and 0<=v<=1 for v in rates)):
        raise ValueError("missing frozen history")
    def priority(c):
        tie = _tie(c.uid,salt)
        if arm == "Random":
            return (tie,)
        if arm in ("A","B"):
            risk = float(c.inverse_alert)
        elif arm == "H":
            risk = float(c.inverse_alert or c.no_text_support)
        elif arm == "L":
            risk = rates[bucket(c)]
        else:
            risk = 0.
        return (-risk,c.margin,tie)
    return tuple(x.uid for x in sorted(pool,key=priority)[:limit])
