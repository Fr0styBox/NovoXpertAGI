"""01.4R shadow only. No customer, target, checker or labels passed to this code.
brain is the earlier Bridge. solve(uid,installed) must use a partial rule table
and return the unique predicted endpoint word or None for a visible donor.
"""
from collections import Counter
from fractions import Fraction
from hashlib import sha256


def four_views(solve,uid,base,complete):
    """Two hypothetical assignments, always fixed to one world per call."""
    if set(complete)!={0,1} or set(base) & set(complete):
        raise ValueError('two distinct test rules required outside the known base')
    out={}
    for label,bits in [('00',()),('10',(0,)),('01',(1,)),('11',(0,1))]:
        out[label]=solve(uid,{**base, **{j:complete[j] for j in bits}})
    full=out['11']
    kind='other'
    if full is not None and out['00']!=full:
        n=int(out['10']==full)+int(out['01']==full)
        kind=('both_needed','one_sufficient','either_sufficient')[n]
    return dict(answers=out,pattern=kind)


def rank(brain,obs,menu,solve,salt='brain-014-v1'):
    """One extra question. A bonus requires a change under one realizable
    installation, corroborated by all surviving assignments for that reply.
    All ties use preregistered opaque IDs. Exact arithmetic on this small menu.
    """
    obs,menu=tuple(obs),tuple(menu)
    fallback,old=brain.rank(obs,menu,policy='trace',salt=salt)
    prior=brain.state(obs)
    if not old:
        return None,dict(mode='stop',ranking={})
    def installed(state):
        return state['rules'] if obs else brain.sandbox_only(state)
    cache={}
    def run(uid,rules):
        key=(uid,tuple(sorted(rules.items())))
        if key not in cache:
            value=solve(uid,dict(rules))
            if value is not None and (not isinstance(value,str) or not value):
                raise ValueError('return a known term or None')
            cache[key]=value
        return cache[key]
    before={u:run(u,installed(prior)) for u in menu}
    alive=prior['alive']
    ranking={}
    values={}
    for u in menu:
        counts=Counter(brain.d[u].predictions[i].answer for i in alive)
        ranking[u]={'unknown':counts.pop(None,0),'branches':[]}
        value=Fraction()
        for answer,k in sorted(counts.items()):
            after=brain.state(obs+((u,answer),))
            if not after['alive']:
                raise ValueError('known predicted reply unexpectedly inconsistent')
            added=set(installed(after))-set(installed(prior))
            gain=[]; cost=[]; uncertain=[]; records=[]
            for v in sorted(set(menu)-{u}):
                x=before[v]
                y=run(v,installed(after))
                alternatives=[brain.d[v].predictions[i].answer for i in after['alive']]
                agree=bool(alternatives) and y is not None and all(a==y for a in alternatives)
                records.append(dict(id=v,old=x,new=y,agreement=agree))
                if x is None and y is not None:
                    if added and agree:
                        gain.append(v)
                    else:
                        uncertain.append(v)
                elif x is not None and x!=y:
                    cost.append(v)
            value+=Fraction(k*(len(gain)-len(cost)),len(alive))
            ranking[u]['branches'].append(dict(reply=answer,weight=[k,len(alive)],
                remaining=list(after['alive']),new_slots=sorted(added),predictable=gain,
                changed_previous=cost,unresolved=uncertain,visible=records))
        ranking[u]['score']=[value.numerator,value.denominator]
        values[u]=value
    pick=min(menu,key=lambda u:(-values[u],sha256((salt+'|'+u).encode()).hexdigest(),u))
    if values[pick]<=0:
        return fallback,dict(mode='fallback_original',ranking=ranking)
    return pick,dict(mode='shadow',ranking=ranking)
