"""Adapter for the previous trace_nt3.trace API. Python 3.10+, standard library.

Inject the local trusted trace and public callbacks for each candidate world.
This file contains no trained state or private reader implementation.
"""
from itertools import product
from bridge import Donor, from_trace


def build_donor(*, uid, root, edges, query, domains, trace_fn, callbacks, slot_of_join,
                risk=0.0):
    """callbacks(assignment) -> (compose(left,right), solve(edges)).

    Bind query in solve. Both callbacks must close over precisely the same
    candidate table. No fallback to complete tables. Use the original emitted
    links, before automatic inferred inverses. No target or evaluator input.
    """
    edges = tuple(edges)
    predictions = []
    for assignment in product(*domains):
        compose, solve = callbacks(assignment)
        result = trace_fn(edges, query, compose, solve)
        predictions.append(from_trace(result, slot_of_join))
    return Donor(uid, root, tuple(predictions), risk)


def smoke(trace_fn, kin):
    """Handwritten interface test on tiny paths. No ERGT weights or benchmark.

    Only a partial table is constructed. This example is intentionally very easy.
    The second donor confirms a value already singled out by the first.
    """
    from bridge import Bridge
    domains = (('grand','child'), ('un','child'))
    keys = (('child','child'), ('sibling','child'))
    base = {('grand','sibling'):'grand', ('child','sibling'):'child'}
    def make(query, values=()):
        rules = dict(base)
        rules.update(zip(keys, values))
        return (lambda a,b: kin.compose(a,b,rules),
                lambda es: kin.solve(es, *query, rules))
    def slot(a,b):
        k = (kin.LEXICON[a][0], kin.LEXICON[b][0])
        return keys.index(k) if k in keys else None
    def row(uid, words):
        es = [(i,i+1,w) for i,w in enumerate(words)]
        q = (0,len(words))
        return build_donor(uid=uid,root='origin-'+uid,edges=es,query=q,domains=domains,
                           trace_fn=trace_fn,callbacks=lambda w: make(q,w),slot_of_join=slot)
    a = row('prior', ['son','daughter'])
    b = row('b', ['daughter','son','brother'])
    c = row('c', ['brother','daughter'])
    system = Bridge(domains,[a,b,c])
    prior = (('prior','granddaughter'),)
    picked, _ = system.rank(prior, ['c','b'])
    accepted = system.state(prior+(('b','grandson'),))['rules']
    assert picked == 'b' and accepted == {0:'grand'}
    es = [(7,8,'daughter'),(8,9,'daughter')]
    target = (7,9)
    before = make(target)[1](es)['answer']
    table = {**base,**{keys[j]:val for j,val in accepted.items()}}
    after = kin.solve(es,*target,table)['answer']
    assert before is None and after=='granddaughter'
    assert system.state(prior)['rules']=={}
    return 'PASS: synthetic interface only, no reader run or transfer evidence'


if __name__=='__main__':
    import argparse, sys
    from pathlib import Path
    ap = argparse.ArgumentParser()
    ap.add_argument('--trace-dir',type=Path,required=True)
    ap.add_argument('--nt3-dir',type=Path,required=True)
    args=ap.parse_args()
    sys.path[:0]=[str(args.trace_dir.resolve()),str(args.nt3_dir.resolve())]
    import trace_nt3, kinship
    print(smoke(trace_nt3.trace, kinship))
