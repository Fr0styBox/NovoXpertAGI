"""Reconstruct two-root support and test binary challenge availability.
Reads either the 01.5 or 01.4R private return as data. Only saved forecasts and receipts. No new reader or checker run.
"""
import sys,json,gzip
from collections import Counter
from itertools import combinations
from zipfile import ZipFile
from routing import rule_probes

def infer(worlds,forecast,mask,receipts):
    viable=[i for i in range(len(worlds)) if all(forecast[u][i] in (None,v) for u,v in receipts.items())]
    def relevant(u,i,j):
        def twin(k):
            return (worlds[i][j]!=worlds[k][j] and all(a==b for t,(a,b) in
                    enumerate(zip(worlds[i],worlds[k])) if t!=j))
        return (forecast[u][i]==receipts[u] and (mask[u][i]>>j)&1 and
                any(twin(k) and forecast[u][k] not in (None,receipts[u]) for k in range(len(worlds))))
    out={}
    if viable and len(receipts)==2:
        for j in range(len(worlds[0])):
            vals={worlds[i][j] for i in viable}
            if len(vals)==1 and all(relevant(u,i,j) for u in receipts for i in viable):
                out[j]=next(iter(vals))
    return out

def run(z):
    prefix,=[p[:-len('plan.json')] for p in z.namelist() if p.endswith(('brain-01-5/plan.json','brain-01-4/plan.json'))]
    modern=prefix.endswith('brain-01-5/')
    def data(name):
        return [json.loads(line) for line in gzip.decompress(z.read(prefix+name+'.jsonl.gz')).splitlines()]
    plan=json.loads(z.read(prefix+'plan.json'))
    rivals=data('rivals')
    support={(r['episode'],r['branch']):r for r in data('support')}
    def receipts(e):
        if modern:return support[e,'all']['receipts']
        return [dict(record_alias=r['donor'],reply=r['reply'],canonical_root=r['root']) for r in
                [support[e,a]['receipts'][-1] for a in ('none','q0','q1','q2','q3')]]
    log=[];counts=Counter(); skipped=[]
    for ep in plan['episodes']:
        e=ep['episode'];ws=ep['completions'];u=ep['prior']
        others=[p for p in plan['episodes'] if p['episode']!=e and p['slots']==ep['slots'] and p['completions']==ws]
        if not others:
            skipped.append(e)
            continue
        partner,=others
        remote=partner['episode']
        raw=receipts(e)+receipts(remote)
        ref={r['record_alias']:r['reply'] for r in raw}
        roots={r['record_alias']:r['canonical_root'] for r in raw}
        assert len(set(roots.values()))==len(roots)==10
        pred={};mask={}
        for donor in roots:
            rows={r['completion']:r['decision'] for r in rivals if r['episode'] in (e,remote) and r['donor']==donor}
            pred[donor]=[rows[i]['answer'] for i in range(len(ws))]
            mask[donor]=[rows[i]['terms'][a]['may'] if a else 0 for i,a in enumerate(pred[donor])]
        for j,v in enumerate(ep['menu']):
            actual=(ref[u],ref[v])
            # Separate fixed menu arms with shared stories, no adaptive selection.
            # Each stress pair has a single shared assignment explaining both replies.
            pairs={(a,b) for a,b in zip(pred[u],pred[v]) if a and b}|{actual}
            for a,b in sorted(pairs):
                rules=infer(ws,pred,mask,{u:a,v:b})
                def probes(keys):
                    return rule_probes(ws,rules,{k:pred[k] for k in keys},roots,{roots[u],roots[v]})
                pool=probes(ep['menu'])
                peer=probes([partner['prior']]+partner['menu'])
                combined=probes(list(roots))
                assert len(combined)==len(pool)+len(peer)
                fallback=pool or peer
                locked=pool[0] if pool else None
                real=(a,b)==actual
                if real and not modern:
                    assert {str(k):v for k,v in rules.items()}==support[e,'q'+str(j)]['rules']
                if real and modern:
                    branch=support[e,'q'+str(j)]['states']['before']
                    assert set(map(int,branch['sets']))==set(rules)
                    assert sorted(branch['rules'].values())==sorted(rules.values())
                wrong=sum(value!=ep['true_values'][i] for i,value in rules.items())
                kind=('actual' if real else 'stress')+('_no_admission' if not rules else '_wrong' if wrong else '_right')
                outcome='stop' if locked is None else ('match' if ref[locked.uid]==locked.expected else 'dispute')
                extra={}
                for label,options in [('peer',peer),('combined',combined),('local_first',fallback)]:
                    p=options[0] if options else None
                    action='stop' if p is None else ('match' if ref[p.uid]==p.expected else 'dispute')
                    extra[label]=dict(eligible=len(options),choice=vars(p) if p else None,outcome=action)
                    counts[label+'_'+kind+'_'+action]+=1
                counts['local_'+kind+'_'+outcome]+=1
                if wrong:counts['wrong_slots']+=wrong
                draws=Counter()
                for subset in combinations([partner['prior']]+partner['menu'],3):
                    options=probes(subset)
                    result='stop' if not options else ('match' if ref[options[0].uid]==options[0].expected else 'dispute')
                    draws[result]+=1
                    counts['peer3of5_'+kind+'_'+result+'_tenths']+=1
                assert sum(draws.values())==10
                log.append(dict(peer3of5=dict(draws),episode=e,menu=j,changed_receipts=int(a!=actual[0])+int(b!=actual[1]),
                            kind=kind,world_reply_pair=[a,b],admitted=rules,bad_slots=wrong,eligible=len(pool),
                            choice=vars(locked) if locked else None,outcome=outcome,other_pools=extra))
    return dict(limits='Post hoc audit, fixed prior/menu branches, joint alternative replies may include two changes. All peer pools are post hoc offline simulations using five released donor aliases of a matching episode. Known aliases only. A mismatch disputes compatibility, never proves which item is wrong. No sibling replay, no independence claim.',totals=dict(counts),excluded_no_exact_peer=skipped,rows=log)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    with ZipFile(sys.argv[1]) as z:print(json.dumps(run(z),indent=2))
