"""Small offline reference for Brain 01.7. No access to labels, product or I/O.
Each donor belongs to ONE versioned scope. Validate lineage, authorization,
reader version and scope before this interface. Use only on synthetic data.
An alternative branch requires explicit adjudication before any real promotion.
"""
from dataclasses import dataclass
from hashlib import sha256
from fractions import Fraction

@dataclass(frozen=True)
class Donor:
    uid: str
    root: str
    ans: tuple  # one ordinary term or None per complete world
    slots: tuple # a frozenset of slot numbers in winner min proofs per world

def check(W,d):
    if not d.uid or not d.root or not W or len(set(map(tuple,W)))!=len(W):
        raise ValueError("missing identity, empty worlds or duplicate assignment")
    if len(d.ans)!=len(W) or len(d.slots)!=len(W) or any(len(w)!=len(W[0]) for w in W):
        raise ValueError("forecast alignment")
    if any(v is not None and (not isinstance(v,str) or not v) for v in d.ans):
        raise ValueError("term expected")

def surviving(W,d,mode,label):
    """Retain a world with no definite prediction. Never interpret silence as NO."""
    check(W,d)
    if mode=='UNKNOWN': return frozenset(range(len(W)))
    if mode not in ('YES','NO','TERM') or not label:raise ValueError("invalid reply")
    return frozenset(i for i,v in enumerate(d.ans) if v is None or ((v==label) == (mode!='NO')))

def projection(W,alive):
    """A diagnostic conclusion, not a promotion gate. Empty means conflict."""
    if not alive: return None
    fixed={}
    for j in range(len(W[0])):
        vals={W[i][j] for i in alive}
        if len(vals)==1:fixed[j]=next(iter(vals))
    return fixed

def positive_gate(W,records):
    """Legacy two-origin positive gate on a separate fresh fork.
    Pass positive ordinary TERM receipts. Binary disagreement is not a term.
    One root can vote at most once even with many endpoints or copied IDs.
    """
    alive=set(range(len(W)))
    for d,value in records: alive &= surviving(W,d,'TERM',value)
    fixed=projection(W,alive)
    if fixed is None: return {},{},frozenset()
    roots={}
    for j,value in fixed.items():
        def votes(d,y,i):
            if d.ans[i]!=y or j not in d.slots[i]:return False
            return any(w[j]!=value and all(u==t for k,(u,t) in enumerate(zip(w,W[i])) if k!=j)
                       and d.ans[h] not in (None,y) for h,w in enumerate(W))
        roots[j]=frozenset(d.root for d,y in records if all(votes(d,y,i) for i in alive))
    return {j:v for j,v in fixed.items() if len(roots[j])>=2}, roots, frozenset(alive)

def second(W,first,value,candidates,focus,excluded=frozenset(),salt='NX017-v1'):
    """Choose a recheck from fresh roots using ONLY a first ordinary term and forecasts.
    Score the fraction of survivors for which the next predicted term would
    reproduce an original slot with two informative sources. The new value
    need not equal the old value. Uniform worlds are a design heuristic.
    """
    A=surviving(W,first,'TERM',value)
    if not A or not focus:return None
    ranks=[]
    for d in candidates:
        check(W,d)
        if d.root in excluded or d.root==first.root:continue
        n=0
        for i in sorted(A):
            y=d.ans[i]
            if y is None:continue
            approved,_,_=positive_gate(W,[(first,value),(d,y)])
            n+=len(set(approved)&set(focus))
        if n:ranks.append((-Fraction(n,len(A)),sha256((salt+'|'+d.uid).encode()).hexdigest(),d.uid,d))
    if len({k[2] for k in ranks})!=len(ranks):raise ValueError('duplicate question alias')
    return min(ranks)[-1] if ranks else None

@dataclass(frozen=True)
class Challenge:
    scope: str  # include version, mapping, reader and solver
    uid: str    # stable ID for this assertion and revision
    root: str   # canonical registered origin, never a user-supplied alias
    compatible: frozenset  # bit/term filter on full W, independent of stale receipts

def review(W,lesson,scope,events,withdrawn):
    """Replay one scope. This is a derived read view, not the native file store.
    withdrawn is a set of (scope, canonical root). Dependencies of unsupported
    positive claims must be recomputed by the caller first. No implicit release.
    """
    if not lesson:raise ValueError('empty lesson')
    universe=set(range(len(W)))
    if not scope or not universe or any(type(j) is not int or not 0<=j<len(W[0]) for j in lesson):
        raise ValueError('bad scope or slot')
    live={}; alive=universe.copy()
    for e in events:
        if e.scope!=scope or (scope,e.root) in withdrawn:continue
        if not e.root or not e.uid or not e.compatible<=universe:raise ValueError('invalid assertion')
        if live.setdefault(e.uid,e)!=e:raise ValueError('contradictory event identity')
        alive.intersection_update(e.compatible)
    extended={i for i,w in enumerate(W) if all(w[j]==v for j,v in lesson.items())}
    if not extended:raise ValueError('lesson outside domain')
    if not alive:return 'CONFLICT',{},frozenset()
    if alive==universe:return 'UNCHECKED',{},frozenset(alive)
    fixed=projection(W,alive)
    flags={j:('EXCLUDED' if not any(W[i][j]==v for i in alive) else
              'FORCED_IN_VIEW' if j in fixed else 'UNRESOLVED') for j,v in lesson.items()}
    return ('DISPUTED' if not alive&extended else 'COMPATIBLE'),flags,frozenset(alive)
