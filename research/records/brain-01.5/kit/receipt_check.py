"""Verify exported inventories, score rows and visible controls. Run on owner ZIP."""
import gzip, sys, json
from collections import Counter
from hashlib import sha256
from zipfile import ZipFile


def run(z):
    if not __debug__:raise RuntimeError('enable assertions')
    assert z.testzip() is None
    root,=[i[:-len('brain-01-4/INDEX.json')] for i in z.namelist() if i.endswith('/brain-01-4/INDEX.json')]
    new=root+'brain-01-4/'
    old=root+'earlier-studies/'
    def load(f):return json.loads(z.read(f))
    def lines(f):return list(map(json.loads,gzip.decompress(z.read(f)).splitlines()))
    idx=load(new+'INDEX.json')
    for item in idx['files']:
        f=item['name']
        data=z.read(new+f)
        assert sha256(data).hexdigest()==item['sha256']
        if 'rows' in item:
            raw=gzip.decompress(data) if f.endswith('.gz') else data
            assert sum(1 for v in raw.splitlines() if json.loads(v))==item['rows']
    hist=load(old+'INVENTORY.json')
    checked=0; gaps=[]; historical={}
    for st in hist['studies']+[{'folder':'shared','files':hist['shared_files']}]:
        n=0
        for item in st['files']:
            name=old+item['name']
            if name not in z.namelist():
                gaps.append((item['name'],'absent'))
                continue
            b=z.read(name)
            if sha256(b).hexdigest()!=item['sha256']:
                gaps.append((item['name'],'digest mismatch'))
            else:checked+=1
            if 'exported_rows' in item and name.endswith('.jsonl.gz'):
                raw=gzip.decompress(b) if name.endswith('.gz') else b
                rows=sum(1 for line in raw.splitlines() if json.loads(line))
                assert rows==item['exported_rows']
                n+=rows
        if 'row_records' in st:
            assert n==st['row_records']
            historical[st['folder']]=n
    score=lines(new+'scores.jsonl.gz')
    roles=Counter()
    def rec(r):
        return (r['episode'],r['arm'],r['condition'],r['case'])
    table={rec(r):r for r in score}
    plan=load(new+'plan.json')
    ids=[(p['episode'],p['arm'],p['condition'],c) for p in plan['scenarios'] for c in p['cases']]
    assert len(table)==len(score)==len(ids) and set(table)==set(ids)
    assert all(r['target_teacher_attempts']==0 for r in score)
    refs={}; ctr=Counter(); facts=Counter()
    support={(s['episode'],s['branch']):s for s in lines(new+'support.jsonl.gz')}
    for e,ep in enumerate(plan['episodes']):
        for j,uid in enumerate(ep['menu']):
            state=support[ep['episode'],'q'+str(j)]
            assert state['receipts'][-1]['donor']==uid
            ctr['menu_rule_branches']+=bool(state['rules'])
            ctr['menu_rule_instances']+=len(state['rules'])
            ctr['U_branches']+=bool(state['gate_U']['rules'])
    target=Counter()
    for (episode,arm,condition,case),r in table.items():
        t,a,b=r['reference'],r['before'],r['after']
        assert refs.setdefault(case,(episode,t))==(episode,t)
        if arm=='trace' and condition=='warm-clean':
            roles[r['role']]+=1
            if t is not None:
                for key,ans in [('old',a),('new',b)]:
                    target[key+'_'+('right' if t==ans else 'open' if ans is None else 'wrong')]+=1
            else:target['unsupported_after_accepted']+=b is not None
        if arm not in ('q0','q1','q2','q3') or condition not in ('warm-clean','warm-corrupt'):continue
        for flag in ('plain table','restored','wrong scope','withdrawn','exact-answer cache','rules removed on a copy'):
            alias=table[episode,arm,condition+'/'+flag,case]
            assert alias['after']==(b if flag in ('restored','plain table') else a)
            facts[flag]+=1
    copied=load(new+'metrics.json')['exploratory_after_the_result']['copied_receipt']
    for r in copied:
        ep,br=r['branch'].split('.')
        assert len(support[ep,br]['rules'])==r['rules_before']
    return dict(manifest_files=len(idx['files']),main_limits=idx['missing'],scores=len(score),
                n_targets=len(refs),trace_role_counts=roles,trace_outcomes=target,branch_checks=facts,
                menu=ctr,alias_summary_only={k:sum(r[k] for r in copied) for k in
                        ('rules_before','rules_after_withdrawal_by_record','rules_after_withdrawal_by_family')},
                older_hash_matches=checked,older_rows=historical,older_inventory_diff=gaps,
                older_status=hist['status'],note='File hashes and row accounting, not replication of the original store or reader.')
if __name__=='__main__':
    with ZipFile(sys.argv[1]) as z:print(json.dumps(run(z),indent=2))
