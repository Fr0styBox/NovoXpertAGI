"""Brain 01.4R. Read-only diagnostics for the NT3 trace API, Python 3.10+.
No teacher or labels. A bit tracks a composition key used at least once.
Different terms, solver snapshots and rule assignments must never be pooled.
"""
from collections import defaultdict
from functools import lru_cache
from heapq import heappush, heappop
from itertools import count
from operator import or_, and_
from functools import reduce


def independent_costs(raw, query, compose):
    """Alternative agenda implementation for positive, unit-cost NT3 leaves.

    Finalized terms only join earlier finalized terms. Each cheaper derivation
    has strictly cheaper children. This cross-check shares the input graph and
    composition callback. It is not an unmerged path enumerator or a fact check.
    """
    frontier, serial = [], count()
    def offer(c,a,b,w):
        if w is not None and a!=b:
            heappush(frontier,(c,next(serial),(a,b,w)))
    for a,b,w in raw:
        offer(1,a,b,w)
    left, right, settled = defaultdict(list), defaultdict(list), {}
    while frontier:
        c,_,e=heappop(frontier)
        if e in settled:
            continue
        a,b,w=e
        settled[e]=c
        for t,r,k in left[b]:
            offer(c+k,a,t,compose(w,r))
        for s,r,k in right[a]:
            offer(c+k,s,b,compose(r,w))
        left[a].append((b,w,c))
        right[b].append((a,w,c))
    return {e[2]:c for e,c in settled.items() if e[:2]==tuple(query)}


def catalogue(tr, query, slot_of_join, *, words=(), reference=None, include_dag=False):
    """One immutable assignment and story. Include the whole shared AND/OR DAG
    for private export if needed. A term's masks describe all cheapest derivations.
    """
    q=tuple(query)
    nodes={node[2]:node for node in tr.costs if node[:2]==q}
    costs={w:tr.costs[node] for w,node in nodes.items()}
    if reference is not None and costs != reference:
        raise ValueError('rival cost mismatch, including a losing or missing label')
    low=min(costs.values(),default=None)
    winners=sorted(w for w,c in costs.items() if c==low)
    expected=dict(status=('no_path' if not winners else 'tie' if len(winners)>1 else 'answered'),
                  answer=winners[0] if len(winners)==1 else None,cost=low)
    if any(tr.outcome[k]!=v for k,v in expected.items()):
        raise ValueError('outcome mismatch')
    dag=[]
    @lru_cache(None)
    def visit(node):
        c=tr.costs[node]
        options=[]
        if c==1:
            masks={0}
        else:
            masks=set()
            for x,y in tr.parents.get(node,()):
                if (tr.costs[x]+tr.costs[y]!=c or x[1]!=y[0] or
                        (x[0],y[1])!=node[:2] or min(tr.costs[x],tr.costs[y])<1):
                    raise ValueError('invalid witness join')
                j=slot_of_join(x[2],y[2])
                if j is not None and (type(j)!=int or not 0<=j<20):
                    raise ValueError('invalid bit index')
                bit=0 if j is None else 1<<j
                masks.update(a|b|bit for a in visit(x) for b in visit(y))
                if include_dag:
                    options.append([list(x),list(y),j])
            if not masks:
                raise ValueError('no whole proof')
        if include_dag:
            dag.append(dict(node=list(node),cost=c,alternatives=sorted(options,key=repr)))
        return frozenset(masks)
    labels={}
    for w in sorted(set(words)|set(nodes)):
        if w not in nodes:
            labels[w]=None
            continue
        masks=visit(nodes[w])
        may,must=reduce(or_,masks),reduce(and_,masks)
        labels[w]=dict(cost=costs[w],masks=sorted(masks),may=may,must=must,
                       union_witnessed=may in masks)
    out=dict(**expected, cheapest=winners, terms=labels)
    if include_dag:
        out['dag']=dag
        if not winners:
            out['blocked_joins']=[[list(a),list(b)] for a,b in tr.gap.get('blocked_joins',())]
            out['blocked_scope']='immediate head-to-tail joins only, not a proof of the missing cause'
    return out


def disagreeing_pairs(masks):
    """Count slot pairs seen somewhere but on no common shortest derivation."""
    union=reduce(or_,masks,0)
    bits=[1<<j for j in range(union.bit_length()) if union>>j&1]
    return [(x.bit_length()-1,y.bit_length()-1) for i,x in enumerate(bits)
            for y in bits[:i] if not any(m&x and m&y for m in masks)]


def stable_answer(catalogues):
    if not catalogues or any(x['status']!='answered' for x in catalogues):
        return None
    answers={x['answer'] for x in catalogues}
    return next(iter(answers)) if len(answers)==1 else None
