"""Read a private, unpacked return directory. Do not execute returned scripts.
Checks decision matrices, accounting and inventory. Not a privacy/security scan.
Run: python -B return_audit.py PATH_TO_RETURN > recount.json
Exit 2 signals an incomplete/invalid return. Keep it and report the reason.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import gzip, json, sys
from pathlib import Path


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def scoring(rows, plan):
    table=defaultdict(Counter)
    expected=set()
    scenarios=set()
    for p in plan:
        g=(p['episode'],p['arm'],p['condition'])
        check(g not in scenarios and bool(p['cases']),'duplicate or empty scenario')
        scenarios.add(g)
        for x in p['cases']:
            check(g+(x,) not in expected,'duplicate case in plan')
            expected.add(g+(x,))
    ids=set()
    gold={}
    for r in rows:
        g=(r['episode'],r['arm'],r['condition'])
        k=g+(r['case'],)
        check(all(isinstance(s,str) and s.strip() for s in k),'bad IDs')
        check(k in expected and k not in ids,'unplanned or duplicate target')
        ids.add(k)
        case=(k[0],k[-1])
        t,a,b=r['reference'],r['before'],r['after']
        check(all(v is None or (isinstance(v,str) and v.strip()) for v in [t,a,b]),'need alias or null')
        check(gold.setdefault(case,t)==t,'reference alias changed within episode')
        calls=r['target_teacher_attempts']
        check(type(calls) is int and calls>=0,'invalid call count')
        c=table[g]
        c['cases']+=1
        c['target_teacher_attempts']+=calls
        if t is None:
            c['unsupported']+=1
            c['unsupported_before']+=a is not None
            c['unsupported_after']+=b is not None
            c['unsupported_new']+=a is None and b is not None
        else:
            def state(x):return 'open' if x is None else 'right' if x==t else 'wrong'
            s,z=state(a),state(b)
            c[s+'->'+z]+=1
            c['net']+=int(z=='right')-int(s=='right')
            c['new_wrong']+=s!='wrong' and z=='wrong'
            c['gains']+=s!='right' and z=='right'
            c['losses']+=s=='right' and z!='right'
    return dict(planned=len(expected),observed=len(ids),missing=len(expected-ids),
                attempts=sum(c['target_teacher_attempts'] for c in table.values()),
                groups=[dict(episode=k[0],arm=k[1],condition=k[2],counts=dict(table[k])) for k in sorted(table)])


def audit(folder):
    idx=json.loads((folder/'INDEX.json').read_text('utf8'))
    check(idx['format']=='brain-return-1','format')
    files={}
    gaps=list(idx['missing'])
    need={'plan','scores','choices','rivals','support','checks','events','metrics','note'}
    for item in idx['files']:
        p=folder/item['name']
        check(p.parent==folder and p.name==item['name'] and p.is_file() and not p.is_symlink(),'invalid local member')
        role=item['role']
        check(role not in files,'one main file per role')
        check(sha256(p.read_bytes()).hexdigest()==item['sha256'],'digest mismatch: '+p.name)
        files[role]=p
        if role in ('metrics','plan'):
            json.loads(p.read_text('utf8'))
        if role in need-{'metrics','plan','note'}:
            n=0
            for _ in lines(p):n+=1
            check(n==item['rows'],'incorrect row count: '+p.name)
            if not n:gaps.append('empty '+role)
    gaps.extend('missing '+role for role in sorted(need-set(files)))
    result=dict(inventory_gaps=gaps)
    if 'scores' in files and 'plan' in files:
        plan=json.loads(files['plan'].read_text('utf8'))
        check(bool(plan['scenarios']),'empty plan')
        result['decisions']=scoring(lines(files['scores']),plan['scenarios'])
    result['inventory_and_target_counts_ok']=not gaps and not result.get('decisions',{}).get('missing',1)
    result['zero_target_calls']=result.get('decisions',{}).get('attempts')==0
    return result


def lines(path):
    with (gzip.open if path.suffix=='.gz' else open)(path,'rt',encoding='utf8') as source:
        for t in source:
            x=json.loads(t)
            check(isinstance(x,dict) and x,'invalid or empty row')
            yield x


if __name__=='__main__':
    result=audit(Path(sys.argv[1]))
    print(json.dumps(result,indent=2))
    if not (result['inventory_and_target_counts_ok'] and result['zero_target_calls']):
        sys.exit(2)
