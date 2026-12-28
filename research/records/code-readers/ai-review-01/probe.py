import sys,json,random,time; from pathlib import Path; from itertools import product
W=Path(r'<WORK>\aireview01'); sys.path[:0]=[r'<WORK>\review01\xr']
import numpy as np, torch, codereader2 as cr
torch.set_num_threads(2); rng=random.Random(20261224)
S='bcdfgklmnprstvz'; V='aeiou'; used=set()
def name():
    while True:
        n=''.join(rng.choice(S)+rng.choice(V) for _ in range(rng.choice((2,3))))
        if n not in used and n not in cr.INDEX: used.add(n); return n
A=dict(add='{s}.add({k})',write='{s}[{k}] = 1',augment='{s}[{k}] += 1')
def make(sets,ab,kind,tag):
    R=[]
    for q in range(sets):
        f,xs,x,k,s,c,z=[name() for _ in range(7)]
        for a,b in ab:
            for op,br in product(('in','not in'),('then','else')):
                act=A[kind].format(s=s,k=k); fl=f'{c} = {c} + 1'
                body=[fl]*a+[act]+[fl]*b; oth=[fl]*rng.choice((0,1))+['pass']
                T,E=(body,oth) if br=='then' else (oth,body)
                L=[f'def {f}({xs}, {s}, {c}):',f'    for {x} in {xs}:',f"        {k} = {x}['{z}']",f'        if {k} {op} {s}:']+['            '+t for t in T]+['        else:']+['            '+t for t in E]+[f'    return {s}']
                code='\n'.join(L)+'\n'; cond=f'{k} {op} {s}'
                R.append(dict(code=code,cond=cond,act=act,y=1 if (op=='in')==(br=='then') else -1,g=f'{tag}{q}-{a}{b}',uid=f'{tag}{len(R)}'))
    return R
AB=list(product((0,1),(0,1)))
D=dict(train=make(24,AB,'add','t'),near=make(12,AB,'add','n'),far=make(12,[(2,2)],'add','f'),write=make(12,[(1,1)],'write','w'),augment=make(12,[(1,1)],'augment','u'))
gold={x['id']:x for x in map(json.loads,open(W/'run01/contrast/scorer/gold.jsonl'))}; F=[]
for r in map(json.loads,open(W/'work/contrast-inputs.jsonl')):
    g=gold[r['id']]; i=r['code'].index('if ')+3; ln=[l.strip() for l in r['code'].splitlines()]; act=next(l for l in ln[4:] if l not in('pass','else:') and not l.startswith('return'))
    F.append(dict(code=r['code'],cond=r['code'][i:r['code'].index(':',i)],act=act,y=1 if g['polarity']=='present' else -1,g=f"{g['variant']}{g['kind']}",uid='x',kind=g['kind']))
D['fixture']=F
def load(seed,rand=False):
    b=torch.load(rf'<WORK>\review01\xr\job\runs\fit-diverse-A1-{seed}\reader.pt',map_location='cpu',weights_only=True)
    if rand: torch.manual_seed(0)
    m=cr.CodeReader2(b['kernel'],b['use_edges']); 
    if not rand: m.load_state_dict(b['state_dict'],strict=True)
    return m.eval()
def spans(r,e):
    out=[]
    for key in('cond','act'):
        i=r['code'].index(('if ' if key=='cond' else '')+r[key])+(3 if key=='cond' else 0); q=(i,i+len(r[key]))
        out.append(next((a,b) for a,b,c,d in e.spans if (c,d)==q))
    return out
def states(rows,m,perm=False):
    X=[]; 
    for k in range(0,len(rows),16):
        ch=rows[k:k+16]; ex=[cr.prepare(r['uid'],r['code']) for r in ch]; cap={}
        if m is None:
            for r,e in zip(ch,ex):
                n=len(e.ids); O=np.zeros((n,7*len(cr.VOCAB)),np.float32)
                for i in range(n):
                    for d in range(-3,4):
                        if 0<=i+d<n: O[i,(d+3)*len(cr.VOCAB)+e.ids[i+d]]=1
                X.append([O[a:b].mean(0) for a,b in spans(r,e)])
            continue
        h=m.norm.register_forward_hook(lambda a,i,o:cap.__setitem__('h',o)); 
        with torch.no_grad(): m(cr.collate(ex),cr.permutation_for(ex,7) if perm else None)
        h.remove()
        for j,(r,e) in enumerate(zip(ch,ex)): X.append([cap['h'][j,a:b].mean(0).numpy() for a,b in spans(r,e)])
    X=np.asarray(X,np.float64); return X[:,0],X[:,1]
def pca(Z):
    mu=Z.mean(0); U,s,Vt=np.linalg.svd(Z-mu,full_matrices=False); k=min(16,int((s>1e-8*s[0]).sum())); P=Vt[:k]; sd=((Z-mu)@P.T).std(0)
    return lambda Q:((Q-mu)@P.T)/sd
out={}
print({k:(len(v),max(len(cr.prepare('q',r['code']).ids) for r in v)) for k,v in D.items()})
for arm,args in dict(ergt=(load('22201'),),ergt2=(load('22202'),),ergt_perm=(load('22201'),True),ergt_random=(load('22201',True),),window=(None,)).items():
    t=time.time(); H={k:states(v,*args) for k,v in D.items()}; px,py=pca(H['train'][0]),pca(H['train'][1])
    def feat(k): x,y=px(H[k][0]),py(H[k][1]); return np.column_stack([x,y,(x[:,:,None]*y[:,None]).reshape(len(x),-1),np.ones(len(x))])
    X=feat('train'); Y=np.array([r['y'] for r in D['train']]); w=np.linalg.solve(X.T@X+np.eye(X.shape[1]),X.T@Y); o={}
    for k,v in D.items():
        ok=np.sign(feat(k)@w)==np.array([r['y'] for r in v]); G={}
        for r,z in zip(v,ok): G.setdefault(r['g'],[]).append(bool(z))
        o[k]=dict(correct=[int(ok.sum()),len(ok)],quartets=[sum(map(all,G.values())),len(G)])
        if k=='fixture': o[k]['by_kind']={q:[int(sum(z for r,z in zip(v,ok) if r['kind']==q)),8] for q in('add_member','write_key','augment_key')}
    o['coefficients']=int(w.size); out[arm]=o; print(arm,{k:(v['correct'],v['quartets']) for k,v in o.items() if k!='coefficients'},round(time.time()-t,1),'s',flush=True)
json.dump(out,open(W/'work/probe.json','w'),indent=1)
