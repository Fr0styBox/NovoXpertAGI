import sys,json,time; from pathlib import Path; from collections import Counter
W=Path(r'<WORK>\aireview01'); sys.path[:0]=[r'<WORK>\review01\xr',str(W/'work')]
import torch, codereader2 as cr, bridge_head
torch.set_num_threads(2)
rows=[json.loads(l) for l in open(W/'work/contrast-inputs.jsonl')]
for seed in('22201','22202'):
    t=time.time(); b=torch.load(rf'<WORK>\review01\xr\job\runs\fit-diverse-A1-{seed}\reader.pt',map_location='cpu',weights_only=True)
    m=cr.CodeReader2(b['kernel'],b['use_edges']); m.load_state_dict(b['state_dict'],strict=True); m.eval()
    cfg=dict(kit=r'<WORK>\seedbrain01\headkit',head=rf'<WORK>\seedbrain01\heads\joint-{seed}.npz'); why=[]
    with open(W/f'work/contrast-{seed}.jsonl','x') as f, open(W/f'work/contrast-{seed}-raw.jsonl','x') as g:
        for r in rows:
            e=cr.prepare('x',r['code'])
            with torch.no_grad(): p=bridge_head.predict(m,cr,e,cfg)[0]
            K={n:s[0] for n,s in p['spans'].items()}; ef={q for a,q,c in p['relations'] if q.startswith('guards_') and K[a]=='condition' and K[c] in('insert_key','append_record')}
            w='answered' if len(ef)==1 else 'mixed_effects' if ef else 'abstained' if p.get('abstain') else 'no_spans' if not K else 'no_guard_relation'
            why.append(w); f.write(json.dumps(dict(id=r['id'],polarity={'guards_seen':'present','guards_unseen':'absent'}[min(ef)] if w=='answered' else 'abstain'))+'\n')
            g.write(json.dumps(dict(id=r['id'],why=w,spans=sorted(K.values()),relations=[[K[a],q,K[c]] for a,q,c in p['relations']]))+'\n')
    print(seed,dict(Counter(why)),round(time.time()-t,1),'s')
