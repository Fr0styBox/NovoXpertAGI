"""Small one-thread counterfactual inference on saved E/N weights (no training)."""
import sys; sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[1]) + ''); sys.path.append(str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/verify01')
import torch, train_branch as t; torch.set_num_threads(1)
from verify import derive,rd
from collections import Counter
near=[r for r in rd('eval/near-inputs.jsonl') if derive(r['code'])['type']=='octet'][:48]
def pre(r,n,mode):
    L=r['code'].split('\n'); c=L[0].split(',')[-1].strip(' ):')
    if mode=='fill': ins=[f'        {c} = {c} + 1']*n
    elif mode=='ifonly': ins=[f'        if {c}:',f'            {c} = 0']
    elif mode=='pad': ins=[f'        {c} = 0']*n
    else: ins=[f'        if {c}:',f'            {c} = 0','        else:',f'            {c} = 0']
    return {**r,'code':'\n'.join(L[:3]+ins+L[3:])}
sets={'orig':near,'fill1':[pre(r,1,'fill') for r in near],'fill3 (+18tok, no else)':[pre(r,3,'fill') for r in near],'ifonly':[pre(r,0,'ifonly') for r in near],'if/else decoy':[pre(r,0,'d') for r in near]}
for arm,seed in(('E',22301),('E',22302),('N',22301),('N',22302)):
    m=t.build(arm,seed); m.load_state_dict(torch.load(t.HERE/f'runs/{arm}-{seed}/model.pt'))
    for n,R in sets.items():
        P=t.predict(m,R); D=[derive(r['code']) for r in R]
        o={b:[(p['main'],d['label'],p['y']) for p,d in zip(P,D) if d['branch']==b] for b in('then','else')}
        ln=len(t.c2.prepare('a',R[0]['code']).ids)-len(t.c2.prepare('a',near[0]['code']).ids)
        print(arm,seed,n,f'shift+{ln}',{b:dict(ok=sum(a==l for a,l,_ in v),n=len(v),abst=sum(a==0 for a,_,_ in v),auxy=dict(Counter(y for *_,y in v))) for b,v in o.items()},flush=True)
