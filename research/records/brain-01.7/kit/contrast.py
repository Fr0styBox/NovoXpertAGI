"""Exploratory value of the reply alphabet on *unchanged* 01.6 joint picks.
No new reader, new questions, new admissions or target predictions.
Use python contrast.py <01.6-return.zip>. Python 3.10+, standard library.
"""
import collections as c, gzip, json, sys, zipfile, hashlib
def analyze(path):
    if not __debug__:raise ValueError("Enable assertions")
    with zipfile.ZipFile(path) as z:
        def get(label,doc=False):
            n,=[k for k in z.namelist() if k.split('/')[-1].split('.')[0]==label]
            v=z.read(n)
            if n.endswith('.gz'):v=gzip.decompress(v)
            return json.loads(v) if doc else list(map(json.loads,v.splitlines()))
        p=get('plan',True)
        E={v['episode']:v for v in p['episodes']}
        R={v['case']:v for v in get('readings')}
        U=get('snapshots')
        P={v['snapshot']:v for v in get('probes') if v['bank']=='joint'}
        F={(v['donor'],v['completion']):v['answer'] for v in get('forecasts')}
        ds=get('scores')
        st=get('events')
        S=get('support')
    for k in ('amendment','plan'):
        assert hashlib.sha256(p[k+'_text'].encode()).hexdigest()==p['identity'][k+'_sha256']
    steps=[z for z in st if z['kind']=='step']
    used={r for u in U if u['kind']=='clean' for r,l in u['receipts']}
    peers=[u for e in E.values() for u in e['peer_bank']]
    assert len(set(peers))==24
    X=c.Counter(R[d]['role'] for d in peers)
    chain=sum(all(any((i,j)==(m,m+1) for i,j,label in v['true']) for m in range(v['question'][1])) and v['question'][0]==0 for v in R.values())
    out={'plan_and_amendment_text_hash_match':True,'steps':len(steps),'failed_steps_s':[s['seconds'] for s in steps if s.get('failed')],'summed_seconds':round(sum(s['seconds'] for s in steps),3),'peer_roles':dict(X),'peer_actually_in_clean_receipts':len(set(peers)&used),'consecutive_export_chains':chain}
    profiles=[]
    for tag in ['stress','clean']:
        G={v['id']:v for v in U if (v['kind']=='clean' if tag=='clean' else v['kind']=='both, adaptive' and v.get('grade') in ['mixed','wrong'])}
        D=c.Counter()
        for sid,v in sorted(G.items()):
            pr=P[sid]
            d=pr['pick']
            ep=E[v['episode']]
            status=pr['reply'] or 'STOP'
            def score(x):
                return 0 if x is None else 1 if x==rec['reference'] else -1
            effect=0
            for rec in ds:
                if rec['arm']=='accept' and rec['condition']==sid:
                    effect+=score(rec['before'])-score(rec['after'])
            D[status+'_n']+=1
            D[status+'_before_less_unchecked_net']+=effect
            if not d:continue
            W=ep['completions']
            observed=R[d]['reference']
            assert observed and observed==pr['answer']
            hypothesis=pr['expected']
            assert status==('YES' if observed==hypothesis else 'NO')
            modes={}
            for mode in ['bit','term']:
                keep=[]
                for i,w in enumerate(W):
                    val=F[d,i]
                    if val is None or (val==observed if mode=='term' else (val==hypothesis)==(status=='YES')):
                        keep.append(i)
                assert keep
                true_ix=W.index(ep['true_values'])
                D[status+'_'+mode+'_true_world_retained']+=int(true_ix in keep)
                modes[mode]=set(keep)
                D[status+'_'+mode+'_surviving_worlds_total']+=len(keep)
                D[status+'_'+mode+'_unique_world']+=int(len(keep)==1)
                wrong=[int(j) for j,a in v['rules'].items() if a!=ep['true_values'][int(j)]]
                right=[int(j) for j,a in v['rules'].items() if a==ep['true_values'][int(j)]]
                def forced(j):
                    return all(W[i][j]==ep['true_values'][j] for i in keep)
                D[status+'_'+mode+'_any_wrong_slot_uniquely_correctable']+=int(any(map(forced,wrong)))
                D[status+'_'+mode+'_all_active_slots_uniquely_correct']+=int(all(map(forced,wrong+right)))
                if v['grade']=='mixed':
                    D[status+'_'+mode+'_mixed_good_slot_forced']+=int(all(map(forced,right)))
            assert modes['term']<=modes['bit']
            D[status+'_strictly_smaller_after_term']+=int(modes['term']<modes['bit'])
            profiles.append([tag,ep['episode'],v['grade'],status,len(W),len(modes['bit']),len(modes['term'])])
        out[tag]=dict(sorted(D.items()))
    out['profiles']=sorted(profiles)
    out['caution']='Diagnostic only. One observed ordinary term reveals more information than one bit. No revival, deployment, substitution or second independent source is implied. Unknown forecasts survive. The two original receipts are deliberately excluded in both views, since their compatibility is at issue.'
    return out
if __name__=='__main__':print(json.dumps(analyze(sys.argv[1]),indent=2))
