"""Post hoc counterfactual recheck under two ordinary labels on 01.6. No training.
Uses a held-out evaluator for simulations, not the observed 01.6 decision path.
"""
from diagnosis import Donor, second, positive_gate
import collections as c, gzip, json, sys, zipfile
def run(path):
    if not __debug__:raise ValueError('Run Python without -O')
    with zipfile.ZipFile(path) as z:
        def read(name,doc=False):
            n,=[k for k in z.namelist() if k.split('/')[-1].split('.')[0]==name]
            v=z.read(n)
            if n.endswith('.gz'):v=gzip.decompress(v)
            return json.loads(v) if doc else list(map(json.loads,v.splitlines()))
        E={v['episode']:v for v in read('plan',True)['episodes']}
        S=read('snapshots')
        P={v['snapshot']:v for v in read('probes') if v['bank']=='joint'}
        F=c.defaultdict(dict)
        for x in read('forecasts'):F[x['donor']][x['completion']]=x
        R={v['case']:v for v in read('readings')}
        Y=read('scores')
    def donor(d):
        pred=F[d]
        return Donor(d,R[d]['canonical_root'],tuple(pred[i]['answer'] for i in range(len(pred))),
                     tuple(frozenset(pred[i]['slots']) for i in range(len(pred))))
    logged={}
    for u in S:
        if not u.get('receipts'):continue
        W=E[u['episode']]['completions']
        learned,_,a=positive_gate(W,[(donor(d),v) for d,v in u['receipts']])
        assert learned=={int(j):v for j,v in u['rules'].items()} and sorted(a)==u['alive']
        key=(u['episode'],tuple(sorted(learned.items())))
        ys={x['case']:x['after'] for x in Y if x['arm']=='accept' and x['condition']==u['id']}
        if ys: assert logged.setdefault(key,ys)==ys
    result={}
    for bank in ('joint','joint_plus_fresh'):
        C=c.Counter()
        unique={u['id']:u for u in S if u['kind']=='both, adaptive' and u.get('grade') in ('mixed','wrong')}
        records=[]; origins=set(); units=set(); pairs=set(); actual=set(); losses=set(); questions=set(); paid=[]
        for sid,u in sorted(unique.items()):
            q=P[sid]
            if q['reply']!='NO':continue
            e=E[u['episode']]
            W=e['completions']
            focus=set(map(int,u['rules']))
            first=donor(q['pick'])
            y=R[first.uid]['reference']
            assert y!=q['expected']
            pool=q['donors_read']+(e['fresh_bank'] if bank=='joint_plus_fresh' else [])
            assert all(E[R[d]['episode']]['completions']==W and E[R[d]['episode']]['slots']==e['slots'] for d in pool)
            C['NO']+=1
            nxt=second(W,first,y,[donor(d) for d in pool],focus,set(u['canonical_roots']))
            revived={}
            if nxt:
                assert nxt.root not in set(u['canonical_roots'])|{first.root}
                C['extra_ordinary_questions']+=1
                label=R[nxt.uid]['reference']
                assert label is not None
                gate,roots,alive=positive_gate(W,[(first,y),(nxt,label)])
                revived={j:v for j,v in gate.items() if j in focus}
                if revived:
                    C['at_least_one_active_slot_earned']+=1
                    C['slot_values_earned']+=len(revived)
                    origins.add((first.root,nxt.root)); units.add(u['episode']);pairs.add(e['twin'])
                    questions.update((first.root,nxt.root))
                    C['changed_slot_values']+=sum(u['rules'][str(j)]!=v for j,v in revived.items())
                    C['distinct_root_pairs_local_simulation']+=int(all(len(roots[j])>=2 for j in revived))
                    all_good=all(v==e['true_values'][j] for j,v in revived.items())
                    C['wrong_values']+=sum(v!=e['true_values'][j] for j,v in revived.items())
                    C['all_active_slots_recovered_correctly']+=int(set(revived)==focus and all_good)
                    C['mixed_with_a_value_earned']+=int(u['grade']=='mixed')
            key=(u['episode'],tuple(sorted(revived.items())))
            records.append([u['episode'],u['grade'],len(focus),bool(nxt),len(revived),key in logged])
            if not revived:continue
            if key not in logged:
                C['earned_without_matching_archived_view']+=1
                continue
            C['earned_with_matching_archived_view']+=1
            for x in Y:
                if x['condition']!=sid or x['arm']!='accept':continue
                def val(a):return 0 if a is None else 1 if a==x['reference'] else -1
                after=val(logged[key][x['case']]); pre=val(x['before'])
                delta=after-pre
                C['matched_view_delta_only']+=delta
                if delta:
                    C['match_transition_'+str(pre)+'_to_'+str(after)]+=1
                    if delta>0:actual.add(x['case'])
                    else:losses.add(x['case'])
                if val(x['after'])==1 and pre==0 and after==1:C['restorations_of_answers_lost_by_bundle_veto']+=1
        C.update({'distinct_pairs':len(pairs),'distinct_episodes':len(units),'distinct_improved_cases':len(actual),'distinct_harmed_cases':len(losses),'ordered_evidence_pairs':len(origins),'distinct_family_roots_for_earned':len(questions)})
        result[bank]={'counts':dict(C),'rows':[list(v) for v in sorted(records)]}
    result['limits']='Additional simulated labels from archived references. A term is richer than a bit. Shared reader, generator and checker. The positive gate uses two distinct family roots, not two independent authorities. Matching views are descriptive only. No live conflict was resolved and no database was written.'
    return result
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),indent=2))
