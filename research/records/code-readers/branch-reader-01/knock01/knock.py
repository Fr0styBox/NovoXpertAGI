import sys,json,time; from collections import defaultdict
B=str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/'; sys.path.insert(0,B)
import torch, branch_reader as br
torch.set_num_threads(2)
rd=lambda f:[json.loads(l) for l in open(B+f,encoding='utf-8')]
c=json.load(open(B+'order_c.json')); c=c if isinstance(c,float) else next(v for v in c.values() if isinstance(v,float))
def rows(p,n=None):
    g={x['id']:x for x in rd(f'eval/{p}-gold.jsonl')}; r=[x|g[x['id']] for x in rd(f'eval/{p}-inputs.jsonl') if g[x['id']]['type']=='octet']
    return r[:n]
far,near=rows('far'),rows('near',64); out={}
for seed in (22301,22302):
  for mode in 'ED':
    m=br.BranchReader(mode,c if mode=='D' else None); m.load_state_dict(torch.load(f'{B}runs/{mode}-{seed}/model.pt')); m.eval()
    hits=defaultdict(list); norm=defaultdict(list); reach=[]
    for name,data in (('near',near),('far',far if mode=='E' else far[:64])):
      for k in range(0,len(data),16):
        R=data[k:k+16]; b,sp,ex=br.make_batch(R)
        with torch.no_grad():
          st,e=m.encode(b); n=e.size(-1); T=torch.arange(n)
          masks={q:torch.ones(len(R),n,n) for q in ('intact','marker','filler','nonlocal','only_marker')}
          for i,(r,s,x) in enumerate(zip(R,sp,ex)):
            u=list(range(*s[1])); S=x.symbols; mk=[]
            for t,w in enumerate(S):
              if w in('if','else'):
                col=next(j for j in range(t,len(S)) if S[j]==':'); mk+= [t,col]
            fill=[t for t in range(len(S)) if t not in mk and t not in range(*s[0]) and t not in u and t>s[0][1]]
            pick=[]
            for t in mk:
              q=min((z for z in fill if z not in pick),key=lambda z:abs(z-t)); pick.append(q)
            if name=='far': reach.append(bool(any(e[i,:,a,t].abs().max()>0 or e[i,:,t,a].abs().max()>0 for a in u for t in mk[(2 if r['branch']=='else' else 0):][:1])))
            def cut(M,js):
              for a in u:
                for j in js: M[i,a,j]=0; M[i,j,a]=0
            cut(masks['marker'],mk); cut(masks['filler'],pick)
            far_=[j for j in range(len(S)) if min(abs(j-a) for a in u)>3]
            cut(masks['nonlocal'],far_); cut(masks['only_marker'],[j for j in far_ if j not in mk])
            norm[name].append(float((e[i].sum(-1)[:,u]+e[i].sum(-2)[:,u]).mean()))
          if mode=='E' and name=='far':
            for q,M in masks.items():
              h=m.context(st,e*M[:,None],b); X,Y=[torch.stack([h[i,s[z][0]:s[z][1]].mean(0) for i,s in enumerate(sp)]) for z in(0,1)]
              p=m.main(torch.cat([X,Y,X*Y],-1)).argmax(-1)
              hits[q]+=[(br.CLASSES[int(v)]==r['label'],r['branch']) for v,r in zip(p,R)]
    a=lambda v:round(100*sum(v)/max(1,len(v)),1)
    out[f'{mode}-{seed}']=dict(acc={q:dict(all=a([x for x,_ in v]),then=a([x for x,y in v if y=='then']),els=a([x for x,y in v if y=='else'])) for q,v in hits.items()},edge_mass={q:round(sum(v)/len(v),3) for q,v in norm.items()},marker_reachable=a(reach))
    print(f'{mode}-{seed}',json.dumps(out[f'{mode}-{seed}']),flush=True)
json.dump(out,open('knock.json','w'),indent=1)
