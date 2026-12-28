"""Read-only warm 01.4 selection audit. Run: python -B choices_check.py RETURN.zip"""
import gzip,json,sys
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations,product
from zipfile import ZipFile

Q=tuple('q'+str(j) for j in range(4))
METRICS=('gains','losses','net','new_wrong','new_unsupported','calls')
def rates(rows,calls):
    g=l=w=u=0
    assert len(rows)==12 and len({r['case'] for r in rows})==12
    for r in rows:
        y,b,a=(r[i] for i in ('reference','before','after'))
        assert r['target_teacher_attempts']==0
        if y is None: u+= b is None and a is not None
        else:
            g+= b!=y and a==y
            l+= b==y and a!=y
            w+= b in (None,y) and a not in (None,y)
    return dict(zip(METRICS,(g,l,g-l,w,u,calls)))

def plain(worlds,prior,answer,donors):
    """Recover split and the expected two-source admission count using answers alone."""
    alive=[i for i,v in enumerate(prior) if v in (answer,None)]
    assert alive
    n=len(alive)
    def credit(pred,i,j):
        return pred[i] is not None and any(pred[k] not in (None,pred[i]) and
            worlds[k][j]!=worlds[i][j] and worlds[k][1-j]==worlds[i][1-j] for k in range(len(worlds)))
    split={}; admission={}; opportunity={}
    for q,pred in donors.items():
        diff=sum(pred[i]!=pred[k] and pred[i]!=None and pred[k]!=None for i,k in combinations(alive,2))
        split[q]=F(2*diff,n*(n-1)) if n>1 else F(0)
        admission[q]=F(0)
        for reply,t in Counter(pred[i] for i in alive if pred[i]!=None).items():
            remain=[i for i in alive if pred[i] in (None,reply)]
            for j in range(2):
                if len({worlds[i][j] for i in remain})==1 and all(
                    credit(prior,i,j) and credit(pred,i,j) for i in remain):
                    admission[q]+=F(t,n)
        opportunity[q]=int(admission[q]>0)
    return alive,split,admission,opportunity

def audit(z):
    root,=[s[:-len('plan.json')] for s in z.namelist() if s.endswith('/brain-01-4/plan.json')]
    plan=json.loads(z.read(root+'plan.json'))
    def rows(name):
        return list(map(json.loads,gzip.decompress(z.read(root+name+'.jsonl.gz')).splitlines()))
    sc=[r for r in rows('scores') if r['condition']=='warm-clean']
    choices=[r for r in rows('choices') if r['regime']=='warm']
    rivals=rows('rivals')
    priors={r['episode']:r['receipts'][0] for r in rows('support') if r['branch']=='none'}
    reports={}; totals={}; picks={}; tie_ranges=[]; max_net=0
    for ep in plan['episodes']:
        e=ep['episode']; m=dict(zip(Q,ep['menu']))
        def forecast(uid):
            found={r['completion']:r['decision']['answer'] for r in rivals if r['episode']==e and r['donor']==uid}
            return [found[i] for i in range(len(ep['completions']))]
        assert priors[e]['donor']==ep['prior']
        alive,split,admission,opportunity=plain(ep['completions'],forecast(ep['prior']),priors[e]['reply'],
                                         {q:forecast(uid) for q,uid in m.items()})
        def ties(v):
            return [k for k,val in v.items() if val==max(v.values())] if max(v.values()) else ['none']
        def tiehash(q):return sha256((plan['salt']+'|'+m.get(q,'none')).encode()).digest()
        def picked(v):return [min(ties(v),key=tiehash)]
        def recorded(arm):
            options=[r for r in choices if r['arm']==arm and r['episode']==e]
            assert len(options)==4
            for r in options:
                q='q'+str(r['menu_index'])
                assert m[q]==r['donor'] and r['alive_before']==alive
                if arm in ('split','trace','forecast'):
                    assert abs(float(split[q])-r['record']['split'])<1e-10
                    assert abs(float(admission[q])-r['record']['forecast'])<1e-10
            return ['q'+str(r['menu_index']) for r in options if r['selected']] or ['none']
        policies={a:recorded(a) for a in ('trace','split','R','H','forecast','admission','risk_trace')}
        gate=admission if max(admission.values()) else split
        assert picked(split)==policies['split'] and picked(gate)==policies['forecast']
        def data(arm):
            return [r for r in sc if r['episode']==e and r['arm']==arm]
        def labels(arm):
            return sorted((r['case'],r['reference'],r['before'],r['after']) for r in data(arm))
        for a,p in policies.items():
            assert len(p)==1 and labels(a)==labels(p[0])
        obs={q:rates(data(q),int(q!='none')) for q in (*Q,'none')}
        max_net+=max(obs[q]['net'] for q in Q)
        policies.update(uniform=Q,uniform_matched=Q if policies['trace']!=['none'] else ['none'],
                        split_tie_average=ties(split),plain_forecast_tie_average=ties(gate),
                        feasible_uniform=ties(opportunity),prior_only=['none'])
        tie_ranges.append([obs[q]['net'] for q in ties(split)])
        for a,qs in policies.items():
            where=totals.setdefault(a,{k:F(0) for k in METRICS})
            for k in METRICS:where[k]+=F(sum(obs[q][k] for q in qs),len(qs))
            picks.setdefault(a,[]).append(list(qs))
        reports[e]=dict(menu=obs,prior_survivors=len(alive),
                        split={q:str(s) for q,s in split.items()},
                        expected_two_source_slots={q:str(s) for q,s in admission.items()})
    tie_distribution=Counter(sum(x) for x in product(*tie_ranges))
    return dict(scope='Clean warm branches only. Counterfactual menus, no model rerun. Feasible-uniform is a post-hoc donor baseline restricted to positive expected admission, computed without proof paths. Calls omit the eight shared earlier receipts.',
                totals={a:{k:float(v) for k,v in t.items()} for a,t in totals.items()},
                split_uniform_ties_exact={k:str(v) for k,v in totals['split_tie_average'].items()},
                split_tie_distribution_of_net=dict(sorted(tie_distribution.items())),
                oracle_one_new_question_net=max_net,picks=picks,episodes=reports)
if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable Python assertions')
    with ZipFile(sys.argv[1]) as z:print(json.dumps(audit(z),indent=2))
