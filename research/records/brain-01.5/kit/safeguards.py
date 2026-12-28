"""Offline specification for 01.5. The private store remains the system under test.
Inputs have already been checked for scope, provenance and authorized origin.
One Root is one upstream receipt lineage, not the name of a row or a whole task.
"""
from dataclasses import dataclass
from hashlib import sha256

@dataclass(frozen=True, order=True)
class Root:
    scope: str
    origin: str

    def __post_init__(self):
        if not all(isinstance(x,str) and x.strip() for x in (self.scope,self.origin)):
            raise ValueError('need an authenticated scope and origin')

@dataclass(frozen=True)
class Receipt:
    alias: str
    root: Root
    payload: str  # normalized full evidence payload ID, not a confidence score

def snapshot(receipts, tombstones):
    """Reconstruct from trusted local events, independent of arrival order.
    A second view of the same underlying observation cannot create new support.
    An alias collision with another root is an invalid import.
    """
    grouped, aliases = {}, {}
    revoked=set(tombstones)
    for r in receipts:
        if not r.payload or not r.alias or not isinstance(r.root,Root):
            raise ValueError('incomplete provenance')
        if aliases.setdefault((r.root.scope,r.alias),r.root)!=r.root:
            raise ValueError('ambiguous record alias')
        grouped.setdefault(r.root,set()).add(r.payload)
    disputed={r for r,v in grouped.items() if len(v)>1 and r not in revoked}
    active={r:next(iter(v)) for r,v in grouped.items() if r not in disputed|revoked}
    return active,disputed


def live_witnesses(scope,alternatives,active):
    """OR over complete root sets. Every AND-set must contain two independent
    recognized observations at a minimum. The actual learner must also establish
    semantic agreement. Derive witnesses afresh from the live evidence on edits.
    """
    valid=set()
    for clause in alternatives:
        roots=frozenset(clause)
        if len(roots)>=2 and all(r.scope==scope and r in active for r in roots):
            valid.add(roots)
    return valid


def choose_premise(old_must,old_may,new_must,new_may,*,alerts=(),salt='brain015',mode='difference'):
    """Choose at most one canonical factual proposition. The control has the
    same pool. Every ID must resolve to a single independently checkable claim.
    """
    om,oy,nm,ny=map(set,(old_must,old_may,new_must,new_may))
    if not om<=oy or not nm<=ny:
        raise ValueError('invalid proof membership')
    pool=(om-ny)|(nm-oy)
    if not all(isinstance(x,str) and x for x in pool):
        raise ValueError('opaque canonical claim IDs required')
    flags=set(alerts)
    if mode=='alert_only':
        pool &= flags
    if mode not in ('difference','alert_only','alert_first'):
        raise ValueError('unknown choice rule')
    return min(pool, key=lambda u:(int(mode=='alert_first' and u not in flags),
               sha256((salt+'|'+u).encode()).digest(),u),default=None)


def decide_after_check(old,new,verdict,old_replay,new_replay):
    """Exact policy of the offline contrast. Return a provisional decision only.
    Replay after a NO must remove just the checked claim and its exact inverse.
    A single YES cannot certify an entire path. Calls never award new authority.
    """
    if old is None or new is None or old==new:
        raise ValueError('need two rival answers')
    if verdict is not False: return None
    live={v for v in (old_replay,new_replay) if v is not None}
    if len(live)==1 and live<={old,new}:
        return next(iter(live))
    return None
