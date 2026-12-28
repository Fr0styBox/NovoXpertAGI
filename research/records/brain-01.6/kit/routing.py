"""Small reference for Brain 01.6. Pure logic for simulated tests only.
Never supplies a reference answer, edits a store, or queries a service.
All IDs must be scoped, stable aliases. Unknown predictions are None.
"""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256

def support(t, canonical):
    """Minimal proof support for one unique winner, from a 01.2T Trace."""
    if len(t.roots)!=1 or t.outcome['answer'] is None:
        raise ValueError('open and tied decisions have no unique proof')
    must,may={},{}
    for node,cost in sorted(t.costs.items(),key=lambda item:item[1]):
        if cost==1:
            must[node]=may[node]=frozenset([canonical(node)])
        else:
            branches=t.parents[node]
            if not branches or any(t.costs[i]+t.costs[j]!=cost for i,j in branches):
                raise ValueError('incomplete or inconsistent proof')
            must[node]=frozenset.intersection(*(must[i]|must[j] for i,j in branches))
            may[node]=frozenset.union(*(may[i]|may[j] for i,j in branches))
    winner,=t.roots
    return must[winner],may[winner]

def exclusive_pick(old,new,new_only):
    """Retrospective baseline for two answered rivals. Zero external checks."""
    if old is None or new is None or old==new:raise ValueError('two different answers required')
    return old if new_only else new

@dataclass(frozen=True)
class Probe:
    uid:str
    expected:str
    separates:int
    alternatives:int
    compatible:int
    @property
    def score(self):return Fraction(self.separates,self.alternatives)

def rule_probes(worlds, admitted, predictions, roots, spent, *, salt='B016-v1'):
    """Predict one binary consistency question from scratch.

    Use all original complete worlds. No earlier receipts constrain a rival.
    Require one known identical prediction in every world with the admitted
    bundle, plus a known differing prediction in at least one rival world.
    The score is the fraction of rival worlds separated, unknowns included
    in the denominator. It is not a posterior probability.
    """
    if not admitted:return []
    if not worlds or len(set(map(tuple,worlds)))!=len(worlds):
        raise ValueError('empty or duplicate worlds')
    width=len(worlds[0])
    if any(len(w)!=width for w in worlds) or any(type(j)!=int or j<0 or j>=width for j in admitted):
        raise ValueError('malformed slot or world')
    inside=[i for i,w in enumerate(worlds) if all(w[j]==v for j,v in admitted.items())]
    if not inside:raise ValueError('bundle incompatible with every original assignment')
    outside=sorted(set(range(len(worlds)))-set(inside))
    if not outside:return []
    result=[]
    for uid,pred in predictions.items():
        if not roots.get(uid) or roots[uid] in spent:continue
        if not isinstance(uid,str) or not uid or len(pred)!=len(worlds):raise ValueError('malformed predictions')
        if any(x is not None and (not isinstance(x,str) or not x) for x in pred):
            raise ValueError('expected a term or null')
        labels={pred[i] for i in inside}
        if None in labels or len(labels)!=1:continue
        expected,=labels
        sep=sum(pred[i] not in (None,expected) for i in outside)
        if sep:result.append(Probe(uid,expected,sep,len(outside),len(inside)))
    return sorted(result,key=lambda p:(-p.score,sha256((salt+'|'+p.uid).encode()).digest(),p.uid))

def route(fact, rule, local_alert):
    """At most one check. fact must already be pivotal and locally checkable."""
    if local_alert and fact is not None:return 'FACT'
    if rule is not None:return 'RULE'
    if fact is not None:return 'FACT'
    return 'STOP'

def disposition(kind, reply):
    """This diagnostic never promotes evidence or revokes a real root."""
    if kind not in ('RULE','FACT','STOP') or reply not in ('YES','NO','UNKNOWN',None):
        raise ValueError('invalid choice or reply')
    if kind=='STOP':
        if reply is not None:raise ValueError('a stop cannot receive a reply')
        return 'unchanged'
    if reply is None:raise ValueError('missing outcome, record explicit UNKNOWN when unresolved')
    if reply!='NO':return 'unchanged'
    return 'quarantine_bundle_on_copy' if kind=='RULE' else 'remove_leaf_and_replay_on_copy'
