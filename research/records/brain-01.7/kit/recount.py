"""Private, read-only independent recount of the Brain 01.6 return. Python 3.10+.
Use python recount.py /path/to/NovoXpertAGI-Brain-01-6-Return.zip
No archive program is executed. The aliases and any external source code stay private.
"""
import collections as co, gzip, hashlib, itertools, json, math, statistics, sys, zipfile
from fractions import Fraction
from pathlib import PurePosixPath

def audit(file):
    if not __debug__: raise RuntimeError("Use normal Python with assertions enabled")
    z=zipfile.ZipFile(file)
    assert len(z.namelist())==len(set(z.namelist())) and sum(x.file_size for x in z.infolist()) < 20_000_000
    assert z.testzip() is None
    base={PurePosixPath(k).name:k for k in z.namelist() if not k.endswith('/')}
    assert len(base)==len([x for x in z.namelist() if not x.endswith('/')])
    def load(name): return json.loads(z.read(base[name]))
    def lines(name):
        fn=name+'.jsonl'
        raw=z.read(base[fn]) if fn in base else gzip.decompress(z.read(base[fn+'.gz']))
        return [json.loads(a) for a in raw.splitlines() if a]
    log={}
    idx=load('INDEX.json')
    for x in idx['files']:
        assert hashlib.sha256(z.read(base[x['name']])).hexdigest()==x['sha256']
    log['manifest_digests']=len(idx['files'])
    p=load('plan.json')
    episodes={x['episode']:x for x in p['episodes']}
    def unique(values,key):
        d={key(x):x for x in values}
        assert len(d)==len(values)
        return d
    R=unique(lines('readings'),lambda x:x['case'])
    roots={k:v['canonical_root'] for k,v in R.items()}
    assert len(R)==len(set(roots.values()))==208
    stats=co.Counter()
    for e,v in episodes.items():
        roles=co.Counter(r['role'] for r in R.values() if r['episode']==e)
        assert roles==dict(prior=1,menu=4,exposed=4,open=4,bank=3,unaffected=2,unsupported=2,open_index=4,rival_index=2)
        assert [list(xs) for xs in itertools.product(*v['domains'])]==v['completions']
        for k in v['peer_bank']:
            assert R[k]['episode']!=e and episodes[R[k]['episode']]['twin']==v['twin']
        assert len(set(v['peer_bank']+v['fresh_bank']+v['menu']+[v['prior']]))==11
    for v in R.values():
        stats['readings']+=1
        stats['reading_errors']+={(t['source'],t['target'],t['word']) for t in v['emitted']}!=set(map(tuple,v['true']))
    FF=unique(lines('forecasts'),lambda x:(x['donor'],x['completion']))
    assert all(v['canonical_root']==roots[v['donor']] for v in FF.values())
    def forecast(d,i):return FF[d,i]['answer']
    def gate(ep,receipts):
        W=ep['completions']
        alive=[i for i in range(len(W)) if all(forecast(d,i) in (None,label) for d,label in receipts)]
        support={}
        admitted={}
        for j in (0,1):
            vals={W[i][j] for i in alive}
            if len(vals)!=1:continue
            def test(d,label,i):
                return forecast(d,i)==label and j in FF[d,i]['slots'] and any(
                    W[i][1-j]==w[1-j] and W[i][j]!=w[j] and forecast(d,h) not in (label,None)
                    for h,w in enumerate(W))
            ok=[d for d,label in receipts if all(test(d,label,i) for i in alive)]
            support[str(j)]=ok
            if len({roots[d] for d in ok})>=2:admitted[str(j)]=vals.pop()
        return alive,support,admitted
    def ranks(ep,prior):
        # Independent implementation using exact fractions and the supplied forecast matrix.
        W=ep['completions']
        obs=[(ep['prior'],prior)]
        alive=gate(ep,obs)[0]; n=len(alive)
        if not n:return set()
        scores={}; backup={}
        for d in ep['menu']:
            counts=co.Counter(forecast(d,i) for i in alive)
            counts.pop(None,None)
            ss=Fraction(0)
            for label,k in counts.items():
                _,_,rules=gate(ep,obs+[(d,label)])
                for slot in rules:
                    occ=sum(any(forecast(t,i)!=None and int(slot) in FF[t,i]['slots'] for i in alive) for t in ep['menu'] if t!=d)
                    ss+=Fraction(k,n)*(1+Fraction(occ,len(ep['menu'])-1))
            scores[d]=ss
            backup[d]=Fraction(sum(m*(sum(counts.values())-m) for m in counts.values()),n*(n-1)) if n>1 else 0
        if not max(scores.values()):scores=backup
        return {d for d in scores if scores[d]==max(scores.values()) and scores[d]>0}
    def salted(uid):return hashlib.sha256(('brain-014-v1|'+uid).encode()).hexdigest()
    snapshots={}
    S=co.defaultdict(set)
    attempts=lines('snapshots')
    stress=set();clean=set()
    for s in attempts:
        receipts=s.get('receipts')
        if not receipts:
            stats['unevaluable_attempts']+=1
            continue
        ep=episodes[s['episode']]
        sid=s['id']; S[sid].add(s['kind'])
        old=snapshots.setdefault(sid,s)
        assert old['receipts']==receipts and old['episode']==s['episode']
        assert [roots[d] for d,label in receipts]==s['canonical_roots'] and len(set(s['canonical_roots']))==2
        alive,support,rules=gate(ep,receipts)
        assert alive==s['alive'] and rules==s['rules'] and (not alive)==s['conflict']
        truth=[v==ep['true_values'][int(j)] for j,v in rules.items()]
        grade=('no admission' if not truth else 'right' if all(truth) else 'mixed' if any(truth) else 'wrong')
        assert grade==s['grade']
        stats['complete_gate_rows']+=1
        if s['kind']=='clean':
            clean.add(sid)
            assert all(R[d]['reference']==y for d,y in receipts)
        if s['kind']=='both, adaptive':
            assert all(forecast(d,s['world'])==y for d,y in receipts)
            if grade in ('mixed','wrong'):
                assert all(R[d]['reference']!=y for d,y in receipts)
                stress.add(sid)
            stats['adaptive_rows']+=1
            stats['adaptive_both_labels_false']+=all(R[d]['reference']!=y for d,y in receipts)
        if s['kind'] in ('both, adaptive','clean'):
            tops=ranks(ep,receipts[0][1])
            k=s['kind']
            stats[k+'_best_trace_score']+=receipts[1][0] in tops
            stats[k+'_same_pick_previous_salt']+=bool(tops) and receipts[1][0]==min(tops,key=salted)
            stats[k+'_ties']+=len(tops)>1
        if s['kind'] in ('prior only','donor only'):
            stats['single_fault_attempts']+=1
            assert sum(R[d]['reference']!=y for d,y in receipts)==1
            stats['single_fault_admissions']+=bool(rules)
    stats['unique_complete_snapshots']=len(snapshots)
    K={sid:v for sid,v in snapshots.items() if v['rules']}
    stats['unique_admitted']=len(K)
    for sid,x in K.items():
        for j,ls in x['support'].items():
            if j not in x['rules']:continue
            stats['active_slot_sets']+=1
            stats['alias_support_not_canonical']+=set(ls)!=set(x['canonical_roots'])
            assert set(ls)=={'family-'+d for d,label in x['receipts']} or set(ls)==set(x['canonical_roots'])
    log['reconstruction']=dict(stats)
    P=unique(lines('probes'),lambda x:(x['snapshot'],x['bank']))
    assert {s for s,k in P}==set(K)
    for (sid,bank),u in P.items():
        assert not set(u['donors_read'])&{d for d,label in K[sid]['receipts']}
        if u['pick']:
            assert u['answer']==R[u['pick']]['reference']
            assert u['reply']==('YES' if u['expected']==u['answer'] else 'NO')
    score=unique(lines('scores'),lambda x:(x['condition'],x['arm'],x['case']))
    assert set(score)=={(x['condition'],x['arm'],d) for x in p['scenarios'] for d in x['cases']}
    for (sid,arm,d),x in score.items():
        assert x['episode']==R[d]['episode']==K[sid]['episode'] and x['reference']==R[d]['reference'] and x['role']==R[d]['role'] and x['target_teacher_attempts']==0
        assert x['before']==score[sid,'accept',d]['before']
    D={sid:sorted(d for h,a,d in score if h==sid and a=='accept') for sid in K}
    def status(pred,ref):return 'O' if pred is None else 'C' if pred==ref else 'W'
    def benefit(v):return {'O':0,'W':-1,'C':1}[v]
    def outcomes(sid,bank,arm='accept',noise=0.,exclude=()):
        ret=co.Counter()
        rev=(1. if bank=='none' else 0.)
        if bank not in ('none','raw'):
            b=P[sid,bank]
            rev={'NO':1-noise,'YES':noise,None:0}[b['reply']]
            ret['queries']=int(bool(b['pick']))
        for d in D[sid]:
            x=score[sid,arm,d]
            if x['role'] in exclude:continue
            ref=x['reference']
            pre=status(x['before'],ref)
            learned=status(x['after'],ref)
            raw=status(score[sid,'accept',d]['after'],ref)
            for end,pr in ((pre,rev),(learned,1-rev)):
                ret['net']+=pr*benefit(end)
                ret[end]+=pr
                ret[pre+'>'+end]+=pr
                ret['from_raw_'+raw+'>'+end]+=pr
                if ref is None and end=='W':ret['unsupported_accept']+=pr
        return ret
    def totals(group,*args,**kw):
        c=co.Counter()
        for sid in sorted(group): c.update(outcomes(sid,*args,**kw))
        return {k:round(v,6) for k,v in sorted(c.items()) if v!=0}
    def grouped(group,bank,noise):
        out=[]
        for k in range(4):
            changes=[]
            for e in sorted(episodes):
                if episodes[e]['twin']!=k:continue
                vals=[outcomes(sid,bank,noise=noise)['net']-outcomes(sid,'raw')['net'] for sid in sorted(group) if K[sid]['episode']==e]
                if vals:changes.append(statistics.mean(vals))
            out.append(round(statistics.mean(changes),6) if changes else None)
        return out
    for label,group in (('clean',clean),('stress',stress)):
        log[label]={'snapshots':len(group),'targets_unique':len({d for sid in group for d in D[sid]}),'actual_sibling_evaluations':sum(len(D[s]) for s in group)}
        g=log[label]
        for bank in ('none','raw','joint','joint3','fresh','leftover','peer','joint, hash order'):
            g[bank]=totals(group,bank)
        g['keep']=totals(group,'raw','keep')
        g['keep+probe']=totals(group,'joint','keep')
        g['excluding_exposed']={f'{k}_{a}':totals(group,k,a,exclude=('exposed',)) for k in ('none','raw','joint') for a in ('accept','keep')}
        g['joint_5pct']=totals(group,'joint',noise=.05)
        g['twin_effects']=[grouped(group,'joint',p) for p in [0,.05,1]]
        g['probe_dispositions']=dict(co.Counter(P[sid,'joint']['reply'] or 'STOP' for sid in group))
        g['distinct_probe_donors']=len({P[sid,'joint']['pick'] for sid in group}-{None})
        g['store_branches']=len([x for x in lines('support') if x['snapshot'] in group])
    oo=lines('snapshot-outcomes')
    for x in oo:
        k=x['arm']
        bank={'no lesson':'none','no check':'raw'}.get(k,k.removeprefix('rule: '))
        v=outcomes(x['snapshot'],bank,x['readout'],{'-':0,'right':0,'five':.05,'flipped':1}[x['checker']])
        assert math.isclose(v['net'],x['net'],abs_tol=1e-8), (bank,x['snapshot'],x['readout'],v['net'],x['net'])
    log['aggregate_rows_recomputed']=len(oo)
    log['recounted_sibling_rows']=len(score)
    st=lines('support')
    store=co.Counter()
    for q in st:
        sid=q['snapshot'];state=q['states']
        assert not q['teacher_attempts'] and q['clean_rebuild']['same']
        assert state['after_withdrawal']['rules']==state['after_replay']['rules']=={}
        assert not set(q['replies_to_late_copies'].values())-{'revoked','withdrawn','unresolved'}
        assert state['before']['rules']==state['gate_again_after_quarantine']['rules']
        assert all(set(v[0])==set(K[sid]['canonical_roots']) for v in state['before']['sets'].values())
        store['checked_support_branches']+=1
        store['repeat_admits_right_or_wrong']+=1
        store['repeat_admits_faulty']+=sid in stress
        store['faulty_with_joint_no']+=sid in stress and P[sid,'joint']['reply']=='NO'
        for branch,aa in q['sibling_answers'].items():
            for d,r in aa['after'].items():
                wanted=score[sid,'accept',d]['after' if branch in ('learned','restored') else 'before']
                assert r['answer']==wanted
                store[branch]+=1
    log['store']=dict(store)
    fresh=[x for x in lines('index-outcomes') if x['set']=='fresh' and x['checker']=='right']
    routes=[x for x in fresh if x['arm']=='route']
    log['actual_route']=dict(co.Counter(x['action'] for x in routes))
    log['c3_fresh_hits']=sum(x['both_options'] and x['alert'] for x in routes)
    log['actual_route_stress']=dict(co.Counter(x['action'] for x in routes if x['snapshot'] in stress))
    log['actual_route_clean']=dict(co.Counter(x['action'] for x in routes if x['snapshot'] in clean))
    log['index_sibling_route_equals_rule_only']=all(x['sibling_net']==outcomes(x['snapshot'],'joint')['net'] for x in routes)
    log['stress_by_episode']=[]
    for sid in sorted(stress,key=lambda k:(K[k]['episode'],k)):
        v=K[sid];old=outcomes(sid,'none')['net'];new=outcomes(sid,'raw')['net']
        log['stress_by_episode'].append([v['episode'],v['grade'],old,new,P[sid,'joint']['reply'] or 'STOP',outcomes(sid,'joint')['net']])
    return log
if __name__=='__main__':
    print(json.dumps(audit(sys.argv[1]),indent=2))
