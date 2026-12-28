"""Limited composition replay from *other donor DAGs*, not sibling labels.
Use python sibling_check.py RETURN16.zip RETURN15.zip. See review for limits.
"""
from collections import defaultdict,Counter
import json,sys
from zipfile import ZipFile
from dag_check import closure,best,read,members

def run(paths):
    if not __debug__:raise RuntimeError('no -O')
    M=defaultdict(dict); A={}
    for i,path in enumerate(paths):
        with ZipFile(path) as z:
            E={e['episode']:e for e in json.loads(members(z,'plan.json'))['episodes']}
            if i==0:
                R={v['case']:v for v in read(z,'readings')}
                T=E
                S={v['id']:v for v in map(json.loads,members(z,'snapshots.jsonl').splitlines()) if v.get('rules')}
                Y=[x for x in read(z,'scores') if x['arm']=='accept']
            for v in read(z,'rivals'):
                ep=E[v['episode']]
                for n in v['decision']['dag']:
                    for l,h,j in n['alternatives']:
                        x=(l[2],h[2]);o=n['node'][2]
                        if j is None:
                            assert A.setdefault(x,o)==o
                        else:
                            assert M[ep['slots'][j],v['values'][j]].setdefault(x,o)==o
                            if ep['true_values'][j]==v['values'][j]:assert A.setdefault(x,o)==o
    cache={}
    C=Counter();miss=set()
    for rec in Y:
        v=S[rec['condition']]
        d=R[rec['case']]
        def ans(learned):
            key=(rec['case'],tuple(sorted(learned.items())))
            if key not in cache:
                G=dict(A)
                for (slot,_),tbl in M.items():
                    if slot in T[v['episode']]['slots']:
                        for g in tbl:G.pop(g,None)
                for j,value in learned.items():G.update(M[T[v['episode']]['slots'][int(j)],value])
                facts={(h['source'],h['target'],h['word']) for h in d['emitted']}
                cost,_,a=best(closure(facts,G,*d['question']))
                cache[key]=(cost,a)
            return cache[key]
        for nm,ref,learned in [('before','old_cost',{}),('after','new_cost',v['rules'])]:
            c,z=ans(learned)
            C['records']+=1
            C['cost_matches']+=c==rec[ref]
            C['answer_matches']+=z==rec[nm]
            if c!=rec[ref] or z!=rec[nm]:miss.add((rec['episode'],rec['case'],c,rec[ref],z==rec[nm]))
    return dict(C,distinct_input_rule_views=len(cache),mismatch_examples=sorted(miss,key=str)[:4],
        caveat="This approximates the alias dictionary from donor DAGs and known slot assignments. It may leave a disabled composition active or omit an unseen mapping. No sibling answer or cost is used to build the table. Does not recover the native rulebook.")
if __name__=='__main__':print(json.dumps(run(sys.argv[1:]),indent=2))
