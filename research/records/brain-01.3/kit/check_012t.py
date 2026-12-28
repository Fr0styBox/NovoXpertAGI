"""Reconcile counts from the owner's private 01.2T ZIP. Never extracts files."""
import sys
from zipfile import ZipFile
from math import comb
import json


def exact(win,loss):
    n=win+loss
    return min(1.,2*sum(comb(n,i) for i in range(min(win,loss)+1))/2**n)


def require(b):
    if not b:
        raise ValueError('inconsistent aggregate')


def reconcile(a,b,p):
    w,l=p['answers_gained'],p['answers_lost']
    require(w-l==a['correct']-b['correct'])
    for key in ('correct','open','wrong'):
        pos=sum(v for k,v in p['moves'].items() if k.endswith(' to '+key))
        neg=sum(v for k,v in p['moves'].items() if k.startswith(key+' to '))
        require(pos-neg==a[key]-b[key])
        if key=='correct': require(pos==w and neg==l)
        if key=='wrong': require(pos==p['new_wrong'])
    for k,v in [('p_answers',exact(w,l)),('p_pairs',exact(p['pairs_better'],p['pairs_worse']))]:
        require(abs(v-p[k])<=.00000501)


def run(path):
    with ZipFile(path) as z:
        files=[i for i in z.infolist() if i.filename.endswith('/metrics.json') and i.file_size<300000]
        require(len(files)==1)
        d=json.loads(z.read(files[0]))
    require(d['schema']=='brain01.2t-return/1')
    r=d["results"]
    arms=r["arms"]
    for k,a in arms.items():
        name,q,h=k.split()
        require(sum(a[f] for f in ('correct','wrong','open'))==(400 if h=='all' else 200))
        if h=='all':
            for key in r['C']['all']:
                require(a[key]==sum(arms[f'{name} {q} {i}'][key] for i in (4,8)))
        reconcile(a,r['C'][h],a['against_C'])
    for key,v in r['pairs'].items():
        pair,q,h=key.split()
        l,b=pair.split('-')
        reconcile(arms[f'{l} {q} {h}'],arms[f'{b} {q} {h}'],v)
    for arm,budgets in r['asked'].items():
        for q,items in budgets.items():
            require(items['confirmed']+items['refuted']==int(q)==sum(items['by_rank'].values()))
    for m,ys in r['curve'].items():
        for q in (0,10,25,50):
            require(ys[q]==arms[f'{m} Q{q} all']['correct'])
    for k,a in d['posthoc_inverse_fill']['arms'].items():
        require(sum(a[f] for f in ('correct','wrong','open'))==400)
    out={}
    for q in (10,25,50):
        t=arms[f'T Q{q} all']
        h=arms[f'H Q{q} all']
        b=r['pairs'][f'T-H Q{q} all']
        counts=[r['asked'][f'T/{i}'][str(q)]['by_rank'] for i in (4,8)]
        urgent=[x.get('1',0)+x.get('2',0) for x in counts]
        out[str(q)]=dict(checks_per_200=q,total_checks=2*q,correct_T=t['correct'],
           correct_H=h['correct'],T_wrong_pairs=t['wrong_pairs'],H_wrong_pairs=h['wrong_pairs'],
           paired_gains=b['answers_gained'],paired_losses=b['answers_lost'],
           exact_two_sided_p=exact(b['answers_gained'],b['answers_lost']),
           tier_1_or_2_by_length=urgent,tier_0_by_length=[q-i for i in urgent])
    return dict(kind="aggregate reconciliation only",arm_rows=len(arms),comparison_rows=len(r['pairs']),
                budgets=out,lower_bound_correct_answers_on_imperfect_graphs_at_50={
                a: max(0,arms[a+' Q50 all']['correct']-arms[a+' Q50 all']['exact_graphs'])
                for a in ('H','T','S','P')},
                trace=d['trace'],reader=d['reader_evidence'])


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),indent=2))
