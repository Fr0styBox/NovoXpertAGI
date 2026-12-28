"""Private retrospective of 01.4R. Usage: python -B clashcalc.py RETURN.zip
Uses de-identified labels after the run only. No reader, teacher or solver execution.
Counterfactual response rules operate on locked outputs. A later request for
verification is recorded as a deferral and its eventual outcome remains unknown.
"""
from collections import Counter, defaultdict, deque
from hashlib import sha256
from zipfile import ZipFile
from pathlib import Path
from itertools import groupby
import sys, gzip, json

def require(cond, text):
    if not cond:
        raise ValueError(text)

def distances(edges, query):
    """Edge counts ignoring type, rules and proof costs. Diagnostic only."""
    source,target = query
    agenda=deque([(source,0)])
    seen=set()
    while agenda:
        x,d=agenda.popleft()
        if x==target:
            return d
        if x in seen:
            continue
        seen.add(x)
        agenda.extend((v,d+1) for u,v,_ in edges if u==x and v not in seen)
    return None

def graph(r):
    predicted={(x['source'], x['target'], x['word']) for x in r['emitted']}
    true=set(map(tuple,r['true']))
    return predicted,true

def summary(rows,perfect):
    counts=Counter()
    for r in rows:
        old,new,gold=r['before'],r['after'],r['reference']
        clash=old is not None and new!=old
        counts['target_teacher_attempts']+=r['target_teacher_attempts']
        if clash:
            counts['old_to_open' if new is None else 'old_to_different_answer']+=1
        if gold is None:
            counts['unsupported_cases']+=1
            if old is None and new is not None:
                counts['new_unsupported_acceptance']+=1
        elif new==gold and old!=gold:
            counts['newly_right']+=1
            if old is None:
                counts['open_to_right']+=1
            if not perfect[r['case']]:
                counts['newly_right_on_incomplete_or_spurious_graph']+=1
        if old is None and new is not None and new!=gold:
            counts['new_false_from_open_including_unsupported']+=1
            counts['of_these_on_exact_graph']+=perfect[r['case']]
        for policy,y in [('before',old),('replace',new),('keep_old',old if clash else new),
                         ('abstain_or_defer',None if clash else new)]:
            if gold is None:
                if y is not None:
                    counts[policy+' unsupported_accepted']+=1
            else:
                state=('open' if y is None else 'right' if y==gold else 'wrong')
                counts[policy+' '+state]+=1
    return {
        'rows':len(rows),
        'changes':{k:v for k,v in counts.items() if ' ' not in k},
        'cases_requiring_new_check_if_always_defer':counts['old_to_open']+counts['old_to_different_answer'],
        'supported_right_wrong_open_then_unsupported_accepted': {
            p:[counts[p+' '+key] for key in ('right','wrong','open','unsupported_accepted')]
            for p in ('before','replace','keep_old','abstain_or_defer')}
    }

def audit(filename):
    with ZipFile(filename) as z:
        item,=[n for n in z.namelist() if n.endswith('/brain-01-4/INDEX.json')]
        root=item.rsplit('/',1)[0]+'/'
        manifest=json.loads(z.read(item))
        def get(name):
            entry,=[x for x in manifest['files'] if x['name']==name]
            data=z.read(root+name)
            require(sha256(data).hexdigest()==entry['sha256'],'digest mismatch')
            if name.endswith('.json'):
                return json.loads(data)
            rows=list(map(json.loads,gzip.decompress(data).splitlines()))
            require(len(rows)==entry['rows'],'incorrect row count')
            return rows
        scores=get('scores.jsonl.gz')
        readings={r['case']:r for r in get('readings.jsonl.gz')}
        plan=get('plan.json')
    expected={(p['episode'],p['arm'],p['condition'],k) for p in plan['scenarios'] for k in p['cases']}
    actual={(r['episode'],r['arm'],r['condition'],r['case']) for r in scores}
    require(len(actual)==len(scores) and actual==expected,'plan coverage')
    perfect={uid:g[0]==g[1] for uid,r in readings.items() for g in [graph(r)]}
    changes=defaultdict(list)
    arms=defaultdict(list)
    for r in scores:
        uid=r['case']
        require(readings[uid]['reference']==r['reference'],'inconsistent reference')
        arms[r['arm']+' | '+r['condition']].append(r)
        if r['before'] is not None and r['after']!=r['before']:
            changes[uid].append(r)
    detail=[]
    for uid,records in sorted(changes.items()):
        r=readings[uid]
        pred,gold=graph(r)
        margins={(e['source'],e['target'],e['word']):e['margin'] for e in r['emitted']}
        extras=[dict(edge=e,margin=margins[e],reverse_observed=any(
                    a==e[1] and b==e[0] for a,b,_ in pred),
                    untyped_distance_if_removed=distances(pred-{e},r['question']))
                    for e in sorted(pred-gold)]
        detail.append(dict(episode=r['episode'],case=uid,role=r['role'],row_count=len(records),
                           transitions=[list(x) for x in sorted({(y['before'],y['after'],y['reference']) for y in records},key=str)],
                           extra=extras,missing=sorted(gold-pred),
                           untyped_distance=distances(pred,r['question']),
                           true_untyped_distance=distances(gold,r['question']),
                           reused_across=[a['arm']+' | '+a['condition'] for a in records]))
    return dict(scope='Post hoc response policies. Overlapping arms reuse the same cases. Deferrals would cost one additional request apiece, with unknown response. Exact graph diagnostics use references during analysis only. Distances ignore types and do not certify typed costs.',
                rows=len(scores),distinct_targets=len({x['case'] for x in scores}),
                attempted_target_calls=sum(x['target_teacher_attempts'] for x in scores),
                unique_cases_with_preexisting_answer_changed=len(detail),
                changed_cases=detail,
                groups={g:summary(rows,perfect) for g,rows in sorted(arms.items())})

if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
