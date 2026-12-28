"""Reference postprocessors for offline shadow tests. No teacher or database access."""
from collections import defaultdict

def anchor_top(edges,evidence):
    """Highest emitted triple by raw witness score for each (anchor, slot).
    Keep exact ties and skip deletions with unavailable evidence. This does
    not recreate the unobserved second-best anchors of the neural network.
    """
    if len(edges)!=len(evidence):raise ValueError('misaligned evidence')
    keep=set(); pools=defaultdict(list)
    for edge,v in zip(edges,evidence):
        if any(k not in v for k in ('anchor','slot','score')):
            keep.add(tuple(edge))
        else:pools[v['anchor'],v['slot']].append((v['score'],tuple(edge)))
    for pool in pools.values():
        best=max(s for s,_ in pool)
        keep.update(edge for s,edge in pool if s==best)
    return frozenset(keep)

def views(edges,form,vocab):
    """A derived edge is never evidence independent of its original. Use supplied
    endpoint forms only, no gold graph. Existing opposite entries take priority.
    """
    ws=vocab['words']
    by_pair={tuple(v):w for w,v in ws.items()}
    graph=frozenset(map(tuple,edges))
    present={(i,j) for i,j,_ in graph}
    if len(present)!=len(graph):raise ValueError('conflicting labels on pair')
    reciprocal=set()
    supplemental={}
    for i,j,w in graph:
        t,mark=ws[w]
        if i not in form or j not in form or form[j]!=mark:continue
        reverse=(j,i,by_pair[vocab['inverse'][t],form[i]])
        if reverse in graph:reciprocal.add((i,j,w))
        if (j,i) not in present:supplemental[reverse]=(i,j,w)
    return graph,frozenset(reciprocal),graph|set(supplemental),supplemental

def triage(edges,form,vocab,decide):
    """decide(graph) must freshly solve and return a label or None.
    The alternative is always a shadow candidate, never a new receipt.
    """
    g,p,q,derived=views(edges,form,vocab)
    a=decide(g); b=decide(p)
    return dict(original=a,reciprocal=b,trigger=a!=b,candidate=decide(q) if a!=b else a,
                proposed_edges=[(e,derived[e]) for e in sorted(derived)] if a!=b else [])
