from mine import *
gold=load('sealed/gold.json'); S=gold['stories']; items={i['id']:i for i in load('run/items.json')}; panel={r['id']:r for r in lines('run/panel.jsonl')}; plans=load('run/plans.json')['plans']; ep={x['episode']:x for x in load('run/episodes.json')}
def g(i,mode):
    ix={p:a for a,p in enumerate(items[i]['people'])}; q=tuple(ix[x] for x in items[i]['question']); s=S[i]
    if mode=='read': return [tuple(x) for x in panel[i]['edges']],q
    full=[(ix[a],ix[b],w) for a,w,b in s['edges']]
    if mode=='full': return full,q
    # the chain alone: follow the chain words from the head
    adj=defaultdict(list)
    for a,b,w in full: adj[a].append((b,w))
    res=[]
    def go(path):
        if len(path)==s['k']+1:
            if path[-1]==q[1]: res.append(path)
            return
        for b,w in adj[path[-1]]:
            if b not in path and w==s['words'][len(path)-1]: go(path+[b])
    go([q[0]]); assert len(res)==1; p=set(zip(res[0],res[0][1:])); return [x for x in full if (x[0],x[1]) in p or (x[1],x[0]) in p],q
for e in plans:
    pr=plans[e]['prior']; r={}
    for m in('chain','full','read'):
        ed,q=g(pr,m); F=[forecast(ed,q,ep[e]['pair'],w) for w in product(*ep[e]['domains'])]; r[m]=(Gate(ep[e]['domains'],{pr:F}).state([(pr,S[pr]['answer'])])['alive'],[a for a,_ in F])
    if len({len(v[0]) for v in r.values()})>1: print('prior',e,r,'stored',gold['episodes'][int(e[1])]['prior_alive_on_true_links'],'extra/missing read links',len(set(g(pr,'read')[0])-set(g(pr,'full')[0])),len(set(g(pr,'full')[0])-set(g(pr,'read')[0])))
# the damaged target in anonymous positions
i=next(i for i in S if S[i]['episode']=='e7' and S[i]['role']=='unaffected' and S[i]['k']==5 and set(g(i,'read')[0])-set(g(i,'full')[0]) and answer(*g(i,'read'),T)!=S[i]['answer'])
rd,q=g(i,'read'); tr,_=g(i,'full'); ex=sorted(set(rd)-set(tr)); print('question',q,'reference',S[i]['answer'],'false links',ex,'true links on those pairs',[x for x in tr if any({x[0],x[1]}=={y[0],y[1]} for y in ex)]); print('hidden',[(SLOT[s],[T[k] for k in SLOT[s]]) for s in ep['e7']['pair']])
t=T; c=closure(rd,t); win=answer(rd,q,t); print('winner',win,'costs',terms(rd,q,t))
def proof(x):
    n=c[x]
    if n==1: return [x]
    for y in c:
        if y[0]==x[0]:
            for z in c:
                if z[0]==y[1] and z[1]==x[1] and c[y]+c[z]==n:
                    r=t.get((LEX[y[2]][0],LEX[z[2]][0]))
                    if r and WORD[r,LEX[z[2]][1]]==x[2]: return [((LEX[y[2]][0],LEX[z[2]][0]),r),proof(y),proof(z)]
print('wrong proof',proof((*q,win)))
