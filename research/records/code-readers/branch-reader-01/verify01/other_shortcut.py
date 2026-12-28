"""Is label 0 on 'other' rows read from the extra parameter / condition position rather than name mismatch?"""
import sys; sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[1]) + ''); sys.path.append(str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/verify01')
import re,torch, train_branch as t; torch.set_num_threads(1)
from verify import derive,rd
from collections import Counter
I=[(r,derive(r['code'])) for r in rd('eval/near-inputs.jsonl')]
O=[r for r,d in I if d['type']=='octet'][:32]; Z=[r for r,d in I if d['type']=='other']
pos=lambda R:sorted({t.make_batch([r])[1][0][0][0] for r in R})
print('cond start token: octet',pos([r for r,d in I if d['type']=='octet']),'after',pos([r for r,d in I if d['type']=='after']),'other',pos(Z))
def addp(r):
    L=r['code'].split('\n'); a=L[0].split(', '); L[0]=', '.join(a[:2]+['zuzuzu']+a[2:]); return {**r,'code':'\n'.join(L)}
def drop(r):
    L=r['code'].split('\n'); a=L[0].split(', '); L[0]=', '.join(a[:2]+a[3:]); return {**r,'code':'\n'.join(L)}
S={'octet orig (want +-1)':O,'octet + unused param (want +-1)':[addp(r) for r in O],'other orig (want 0)':Z,'other, param dropped (want 0)':[drop(r) for r in Z]}
for arm,seed in(('E',22301),('E',22302),('N',22301)):
    m=t.build(arm,seed); m.load_state_dict(torch.load(t.HERE/f'runs/{arm}-{seed}/model.pt'))
    for n,R in S.items():
        P=t.predict(m,R); D=[derive(r['code'])['label'] for r in R]
        print(arm,seed,n,'correct',sum(p['main']==d for p,d in zip(P,D)),'/',len(R),'abstain',sum(p['main']==0 for p in P),flush=True)
