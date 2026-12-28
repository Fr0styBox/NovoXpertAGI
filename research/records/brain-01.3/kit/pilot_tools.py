"""Brain 01.3. Standard-library helpers for a private simulation.

Keep simulated_reply in the evaluator, never in the planner. These helpers
do not implement the ERGT reader, ground truth or the graph store.
"""
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite
import json


def _id(s):
    return type(s) is str and bool(s.strip())


def choose(order_h, order_t, tiers, used, turn, policy):
    """Return one opaque canonical ID and route, with no access to the labels.

    T and H are frozen orders over the same initial proposals. In Mix the
    schedule is T,T,T,H,H. A T slot falls back to H when no urgent item
    remains. A shared selection can be drawn through either route.
    """
    h,t=list(order_h),list(order_t)
    if (len(h)!=len(set(h)) or len(t)!=len(h) or set(h)!=set(t) or set(h)!=set(tiers)
            or any(not _id(x) for x in h) or any(type(v) is not int or v not in (0,1,2)
                                               for v in tiers.values())):
        raise ValueError("invalid pools or tier map")
    if type(turn) is not int or turn<1 or policy not in ('H','T','Mix'):
        raise ValueError("invalid selection")
    used=set(used)
    if not used<=set(h):
        raise ValueError("unknown prior claim")
    if policy=='T' or (policy=='Mix' and (turn-1)%5<3):
        for x in t:
            if x not in used and tiers[x]>0:
                return x,"T"
    return next(((x,"H") for x in h if x not in used),(None,"stop"))


def proof_control(order_h, in_proof):
    """Query-aware comparator. Stable H ordering inside two groups."""
    h=list(order_h)
    if len(h)!=len(set(h)) or set(h)!=set(in_proof) or any(type(v)!=bool for v in in_proof.values()):
        raise ValueError("invalid proof map")
    return tuple(sorted(h,key=lambda uid:not in_proof[uid]))


def simulated_reply(truth, *, story, claim, replica, checker, rate, shared=False):
    """One precommitted error bit per story/claim/replica/checker.

    Opaque claim identities must remain identical across policies and inverse forms.
    Include no policy, step, budget, label, or noise rate in the draw.
    """
    if type(truth) is not bool or type(shared) is not bool or not _id(story) or not _id(claim):
        raise ValueError("invalid oracle record")
    if type(replica) is not int or replica<0 or checker not in ('A','B'):
        raise ValueError("invalid checker or replica")
    if type(rate) not in (int,float) or not isfinite(rate) or rate not in (0,.05,.10):
        raise ValueError("unsupported synthetic error rate")
    key=['01.3-noise-v1',story,claim,replica,'A' if shared else checker]
    random_bits=sha256(json.dumps(key,separators=(',',':')).encode()).digest()[:8]
    u=int.from_bytes(random_bits,'big')/(2**64)
    return truth != (u<rate)


@dataclass(frozen=True)
class Receipt:
    state: str
    applied: object
    calls: int


def verify(first, *, changes_decision, require_second, second=None, shared=False):
    """Budget-aware resolution for one proposed intervention.

    A pending check uses one slot and makes no change. Provide the second
    later and debit only the incremental cost. No persistent write is authorized.
    """
    if any(type(v) is not bool for v in (first,changes_decision,require_second,shared)):
        raise ValueError("expected boolean controls")
    if not changes_decision or not require_second:
        if second is not None:
            raise ValueError("extra reply")
        return Receipt('provisional',first,1)
    if second is None:
        return Receipt('pending',None,1)
    if type(second) is not bool:
        raise ValueError("invalid second reply")
    if shared:
        return Receipt('dependent',None,2)
    if first != second:
        return Receipt('conflict',None,2)
    return Receipt('corroborated',first,2)


def outcomes(truth, guesses):
    """For one original query and two future queries, all answerable in this pilot."""
    y=list(truth)
    x=list(guesses)
    if len(y)!=3 or len(x)!=3 or not all(_id(t) for t in y) or any(
            a is not None and not _id(a) for a in x):
        raise ValueError("need three sealed targets and three readings")
    return tuple('correct' if v==t else ('open' if v is None else 'wrong') for v,t in zip(x,y))
