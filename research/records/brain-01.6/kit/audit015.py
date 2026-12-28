"""Recount public-to-owner aliases and scores in the sealed Brain 01.5 return.
No model inference, independent label creation or re-execution of a store.
Usage: python -B audit015.py RETURN.zip
"""
import gzip, json, sys
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from zipfile import ZipFile
from routing import exclusive_pick

def run(z):
    assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
    path,=[n[:-len('INDEX.json')] for n in z.namelist() if n.endswith('brain-01-5/INDEX.json')]
    index=json.loads(z.read(path+'INDEX.json'))
    data={}
    for f in index['files']:
        name=f['name'];raw=z.read(path+name)
        assert sha256(raw).hexdigest()==f['sha256']
        if 'rows' in f:
            if name.endswith('.gz'):raw=gzip.decompress(raw)
            data[f['role']]=[json.loads(s) for s in raw.splitlines()]
            assert len(data[f['role']])==f['rows']
    plan=json.loads(z.read(path+'plan.json'))
    def key(p):return p['episode'],p['arm'],p['condition']
    ids=[key(p)+(i,) for p in plan['scenarios'] for i in p['cases']]
    scores={key(r)+(r['case'],):r for r in data['scores']}
    assert set(ids)==set(scores) and len(ids)==len(scores)==len(data['scores'])
    refs={};primary=Counter();byrole=Counter(); gains=Counter()
    def status(r,which):
        x=r[which]
        return 'open' if x is None else 'right' if x==r['reference'] else 'wrong'
    for (e,a,c,i),r in scores.items():
        assert refs.setdefault(i,(e,r['reference']))==(e,r['reference']) and r['target_teacher_attempts']==0
        if c!='accept':continue
        b,d=(status(r,k) for k in ('before','after'))
        if r['reference'] is not None:gains[e,a]+=int(d=='right')-int(b=='right')
        if a!='trace':continue
        role='designated' if r['role'].startswith('slot') else r['role']
        byrole[role+'_'+b+'>'+d]+=1
        if r['reference'] is not None:primary[b+'>'+d]+=1
        else:assert r['before'] is r['after'] is None
        for cond in ('source withdrawn','restored','rules removed'):
            assert scores[e,a,cond,i]['after']==r['after' if cond=='restored' else 'before']
    totals=Counter();eps={}; count=Counter();attr=Counter()
    for ep in plan['episodes']:
        e=ep['episode']
        opts=[o for o in data['choices'] if o['episode']==e and o['regime']=='warm']
        def armchoices(arm):
            return {('q'+str(o['menu_index'])):o for o in opts if o['arm']==arm}
        def pick(arm):
            q,=[q for q,o in armchoices(arm).items() if o['selected']]
            return q
        trace=armchoices('trace')
        assert all(ep['menu'][int(q[1])]==o['donor'] for q,o in trace.items())
        sel=pick('trace')
        assert sel==pick('forecast')
        for i,(eid,gold) in refs.items():
            if eid!=e:continue
            r=scores[e,'trace','accept',i]
            assert all(scores[e,a,'accept',i]['after']==r['after'] for a in ('forecast',sel))
            if gold and r['after']==gold and r['before']!=gold:
                j=int(r['role'][-1])
                attr['confirmation' if len({ep['completions'][n][j] for n in trace[sel]['alive_before']})==1 else 'new_resolution']+=1
        def options(k):
            vals={q:o['record'][k] for q,o in trace.items()}
            return sorted(q for q in vals if vals[q]==max(vals.values()))
        assert options('trace')==options('forecast')==options('admission')
        positive=[q for q,o in trace.items() if o['record']['forecast']>0]
        for q in trace:
            count['score_positive='+str(q in positive)+',gain='+str(gains[e,q]>0)]+=1
        choices={'uniform':sorted(trace),'positive_forecast':positive,'split_best_ties':options('split'),
                 'trace_best_ties':options('trace'),'actual_trace':[sel],'actual_forecast':[pick('forecast')],
                 'actual_split':[pick('split')],'R':[pick('R')],'oracle':[max(trace,key=lambda q:gains[e,q])]}
        for a,qs in choices.items():totals[a]+=Q(sum(gains[e,q] for q in qs),len(qs))
        eps[e]=dict(gains={q:gains[e,q] for q in trace},choices=choices)
    legacy=data['lifecycle']
    assert all(x['equals_clean_rebuild'] and x['unrelated_kept'] for x in legacy)
    support=Counter(legacy_before=sum(x['old_code']['live_after'] for x in legacy),
                    legacy_after=sum(x['live_after_withdrawal'] for x in legacy),
                    legacy_late=sum(x['live_after_late_copy'] for x in legacy))
    for t in data['support']:
        assert t['clean_rebuild']['same'] and t['teacher_attempts']==0 and not t['stale_rules_served']
        support['rebuilds']+=1
        if t['branch']=='none':continue
        b=t['states']['before'];a=t['states']['after_withdrawal'];late=t['states']['after_replay']
        q=t['withdrawn_root']
        assert q in b['origins'] and q not in a['origins'] and q not in late['origins'] and q in a['other_origins']
        live={i:[p for p in paths if q not in p] for i,paths in b['sets'].items() if any(q not in p for p in paths)}
        assert live==a['sets']==late['sets'] and a['rules']==late['rules']
        assert all(len(set(p))>=2 and set(p)<=set(a['origins']) for paths in live.values() for p in paths)
        support['withdrawals']+=1;support['nonempty']+=bool(b['rules'])
        support['rules_before']+=len(b['rules']);support['rules_after']+=len(a['rules'])
    def report(rows):
        flips=[r for r in rows if r['clash']]
        stats=Counter();stories={}
        for r in rows:
            s=status(r,'old')+'>'+status(r,'new')
            assert s==r['kind']
            stories.setdefault(s,set()).add(r['id'])
        for r in flips:
            x,y,g=r['old'],r['new'],r['reference']
            assert x and y and x!=y
            new_only=r['locked']['new_side']
            stats['keep']+=x==g;stats['accept']+=y==g
            stats['exclusive']+=exclusive_pick(x,y,new_only)==g
            stats['exclusive_present']+=bool(new_only)
            stats['gap2']+=(y if r['old_cost']-r['new_cost']>=2 else x)==g
            stats['new_shorter']+=r['new_cost']<r['old_cost']
            for p in ('alert_first','alert_only','difference'):
                pool=[t for t in r['claims'] if p in t['in_policies']]
                assert sorted(t['claim'] for t in pool)==sorted(r['locked']['menu'][p])
                stats[p+'_calls']+=bool(pool)
                for label,noise in [('right',0),('five',Q(1,20)),('flipped',1)]:
                    val=Q(x==g)
                    if pool:
                        for t in pool:
                            no=noise if t['true'] else 1-noise
                            val+=Q((int((t['after_no'] or x)==g)-int(x==g)),len(pool))*no
                    stats[p+'_'+label]+=val
        return dict(transitions=Counter(r['kind'] for r in rows),clashes=len(flips),
                    distinct_IDs={k:len(v) for k,v in stories.items()},
                    any_new_error_ids=len(stories.get('open>wrong',set())|stories.get('right>wrong',set())),
                    clash_correct_and_cost={k:float(v) for k,v in stats.items()})
    return dict(inventory=len(index['files']),planned_scores=len(ids),unique_targets=len(refs),
                recorded_study_cost=next(x for x in data['events'] if x['kind']=='total'),
                trace_supported=primary,trace_all_by_role=byrole,trace_designated_slot_attribution=attr,
                full_menu=count,episodes=eps,net_by_arm={k:float(v) for k,v in totals.items()},lifecycle=support,
                **{track:report([r for r in data['clashes'] if r['track']==track]) for track in ('natural','challenge')},
                limits='Opaque alias export only. Ties averaged. Rule comparisons on exposed outcomes are exploratory. Repeated IDs and scopes are dependent. Challenge IDs are not distinct families.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    with ZipFile(sys.argv[1]) as z:print(json.dumps(run(z),indent=2))
