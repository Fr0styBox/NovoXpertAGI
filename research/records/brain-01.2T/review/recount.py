import json,csv,re,hashlib,random,importlib.util,time
from math import comb
from collections import Counter
R='<WORK>/brain012/'
sp=importlib.util.spec_from_file_location('kin','<WORK>/brain01/engine/src/ergt/nt3/kinship.py');K=importlib.util.module_from_spec(sp);sp.loader.exec_module(K)
csv.field_size_limit(10**9)
with open('<NT3_HOME>/data/nt3/train.csv',encoding='utf-8',newline='') as f:
    rules=K.derive_type_rules(r['proof_state'] for r in csv.DictReader(f))
print('rules',len(rules))
J=lambda p:json.load(open(R+p,encoding='utf8'))
items={i['id']:i for i in J('run/items.json')};lab=J('sealed/labels.json');L=J('run/lists.json');asked=J('run/asked.json');SC=J('run/scores.json')
panel={}
for l in open(R+'run/panel.jsonl',encoding='utf8'):
    r=json.loads(l);r.pop('logits');panel[r['id']]=r
print('ids equal',set(items)==set(lab)==set(panel),'names alphabetical',all(list(i['genders'])==sorted(i['genders']) for i in items.values()),'item keys',{tuple(i) for i in items.values()})
names={i:list(x['genders']) for i,x in items.items()}
sex={i:list(x['genders'].values()) for i,x in items.items()}
Q={i:tuple(names[i].index(n) for n in x['question']) for i,x in items.items()}
gold={i:{(names[i].index(a),names[i].index(b),w) for a,w,b in lab[i]['edges']} for i in lab}
C={i:frozenset(map(tuple,r['edges'])) for i,r in panel.items()};A={i:frozenset(map(tuple,r['A']['edges'])) for i,r in panel.items()}
def inv(i,e):return (e[1],e[0],K.inverse_word(e[2],sex[i][e[0]]))
def grp(i,e):
    r=inv(i,e);return frozenset([e,r]) if inv(i,r)==e else frozenset([e])
memo={}
def ans(i,g):
    g=frozenset(g);k=(i,g)
    if k not in memo:memo[k]=K.solve(sorted(g),*Q[i],rules)['answer']
    return memo[k]
def app(base,rep):
    ys=[e for g,y in rep if y for e in g];no={e for g,y in rep if not y for e in g};sl={e[:2] for e in ys}
    return frozenset({e for e in base if e not in no and e[:2] not in sl}|set(ys))
# 0 gold sanity
print('gold solves to target',sum(ans(i,gold[i])==lab[i]['target'] for i in gold),'gold inverse closed',sum(all(inv(i,e) in gold[i] for e in gold[i]) for i in gold),'question pair stated in gold',sum(any(set(e[:2])==set(Q[i]) for e in gold[i]) for i in gold),'reader status==solver',sum(ans(i,C[i])==panel[i]['status'][0] for i in C))
# 1 replies
bad=0;n=0;mal=0;dup=0;strat=0
for a,xs in asked.items():
    for x in xs:
        g=[tuple(e) for e in x['group']];n+=1;bad+=x['reply']!=all(e in gold[x['story']] for e in g);mal+=grp(x['story'],g[0])!=frozenset(g);strat+=items[x['story']]['k']!=int(a.split('/')[1])
    dup+=len(xs)-len({(x['story'],str(x['group'])) for x in xs})
print('1 replies',n,'bad',bad,'malformed',mal,'dups',dup,'wrong stratum',strat)
# 2
st=lambda i,a:'correct' if a==lab[i]['target'] else 'open' if a is None else 'wrong'
def wp(i,g):
    m={e[:2]:e[2] for e in g};assert len(m)==len(g);t={e[:2]:e[2] for e in gold[i]};return sum(m.get(p)!=t.get(p) for p in {**m,**t})
def sign(g,l):
    n=g+l;return min(1.,sum(comb(n,j) for j in range(n+1) if abs(2*j-n)>=abs(g-l))/2**n)
res={};mis=[];chk=0
def cmp(tag,mine,theirs):
    global chk
    for k,v in mine.items():
        chk+=1
        if abs(theirs[k]-v)>6e-6:mis.append((tag,k,v,theirs[k]))
for arm in 'CHTSPBAM':
    for q in (25,50):
        out={}
        rep={i:[] for i in items}
        if arm!='C':
            for k in '48':
                for x in asked[f'{arm}/{k}'][:q]:rep[x['story']].append((frozenset(map(tuple,x['group'])),x['reply']))
        for i in items:
            g=app(A[i] if arm=='A' else C[i],rep[i]);out[i]=(st(i,ans(i,g)),wp(i,g),g)
        res[arm,q]=out
        for k in (4,8,0):
            o=[v for i,v in out.items() if not k or items[i]['k']==k];c=Counter(v[0] for v in o)
            m=dict(correct=c['correct'],wrong=c['wrong'],open=c['open'],wrong_pairs=sum(v[1] for v in o))
            kk=str(k or 'all');cmp((arm,q,kk),m,SC['C'][kk] if arm=='C' else SC['arms'][f'{arm} Q{q} {kk}'])
            if not k:print(arm,q,m)
for a,b in ('TH','ST','PS'):
    for q in (25,50):
        for k in (4,8,0):
            I=[i for i in items if not k or items[i]['k']==k]
            f=lambda i,z:res[z,q][i][0]=='correct'
            g=sum(f(i,a) and not f(i,b) for i in I);l=sum(f(i,b) and not f(i,a) for i in I)
            m=dict(answers_gained=g,answers_lost=l,p_answers=sign(g,l));cmp((a+b,q,k),m,SC['pairs'][f"{a}-{b} Q{q} {k or 'all'}"])
            print(a+'-'+b,q,k or 'all',g,l,round(m['p_answers'],5),'pairs diff',sum(res[a,q][i][1]-res[b,q][i][1] for i in I))
print('2 values compared',chk,'mismatch',mis)
# 3 own ids, own H, own tiers
uid=lambda i,g:hashlib.sha256(json.dumps(["74100009",i,sorted(map(list,g))],separators=(',',':')).encode()).hexdigest()[:20]
def tier(i,E,g):
    a=ans(i,E);n=ans(i,E-g)
    if a is not None:return 2 if n is not None and n!=a else 0
    return int(n is not None or ans(i,app(E,[(g,True)])) is not None)
T=K.INVERSE_TYPE;ty=lambda w:K.LEXICON[w][0]
info={};G={};feat={}
for i in items:
    S=[]
    for s in re.split(r'(?<=[.!?])\s+',items[i]['text']):
        toks=set(re.findall(r'[a-z]+(?:-[a-z]+)*',re.sub(r'\[[^\]]+\]',' ',s).lower()))
        S.append((set(re.findall(r'\[([^\]]+)\]',s)),{ty(w) for w in K.WORDS if w in toks or w+'s' in toks}))
    mar={tuple(e):m for e,m in zip(panel[i]['edges'],panel[i]['margins'])};P={e[:2]:e[2] for e in C[i]}
    for g in {grp(i,e) for e in C[i]}:
        h=g&C[i];u=uid(i,g);G[u]=(i,g)
        al=any((a[1],a[0]) not in P or ty(P[a[1],a[0]])!=T[ty(a[2])] for a in h)
        cu=any(not any(names[i][a] in p and names[i][b] in p and (ty(w) in t or T[ty(w)] in t) for p,t in S) for a,b,w in h)
        feat[u]=(al,cu,min(mar[e] for e in h))
ids={u for t in L['tiers'].values() for u in t};print('3 ids map',ids==set(G),len(G))
tie=lambda u:hashlib.sha256(('brain-01.2-fixed|'+u).encode()).digest()
random.seed(5);samp=random.sample([i for i in items if items[i]['k']==4],30)+random.sample([i for i in items if items[i]['k']==8],30)
mt={u:tier(i,C[i],g) for u,(i,g) in G.items()}
print('tier mismatch: sample60',sum(mt[u]!=L['tiers'][i][u] for i in samp for u in L['tiers'][i]),'of',sum(len(L['tiers'][i]) for i in samp),'nonzero in sample',sum(L['tiers'][i][u]>0 for i in samp for u in L['tiers'][i]),'| all',sum(mt[u]!=L['tiers'][i][u] for u,(i,g) in G.items()),'counts',Counter(mt.values()))
for k in (4,8):
    pool=[u for u,(i,_) in G.items() if items[i]['k']==k]
    H=sorted(pool,key=lambda u:(-(feat[u][0] or feat[u][1]),feat[u][2],tie(u)));tt={u:L['tiers'][G[u][0]][u] for u in pool}
    TT=sorted(H,key=lambda u:-tt[u])
    Hs=L['lists'][f'H/{k}'];Ts=L['lists'][f'T/{k}'];pos={u:n for n,u in enumerate(Hs)}
    ok=[u for u in Ts if tt[u]==0]
    print(k,'H==own',H[:50]==Hs,'T==own',TT[:50]==Ts,'tiered in stratum',sum(v>0 for v in tt.values()),'tiered in T',sum(tt[u]>0 for u in Ts),'tier0 part is H prefix',ok==[u for u in Hs if tt[u]==0][:len(ok)])
    for a in 'HTBM':
        if [(x['story'],frozenset(map(tuple,x['group']))) for x in asked[f'{a}/{k}']]!=[G[u] for u in L['lists'][f'{a}/{k}']]:print('asked!=list',a,k)
# S rewalk
for k in (4,8):
    I=[i for i in items if items[i]['k']==k];rep={i:[] for i in I};done=set();cur=dict(mt);by={i:[u for u in G if G[u][0]==i] for i in I};log=[]
    for _ in range(50):
        u=min((u for i in I for u in by[i] if u not in done and u in cur),key=lambda u:(-cur[u],-(feat[u][0] or feat[u][1]),feat[u][2]))
        i,g=G[u];done.add(u);y=g<=gold[i];rep[i].append((g,y));log.append((i,g));E=app(C[i],rep[i])
        for v in by[i]:
            cur.pop(v,None)
            if G[v][1]&E:cur[v]=tier(i,E,G[v][1])
    print('S walk',k,log==[(x['story'],frozenset(map(tuple,x['group']))) for x in asked[f'S/{k}']])
# 4 alternatives
def rowp(t,gr):
    s={i:st(i,ans(i,gr[i])) for i in items};c=Counter(s.values());print(t,dict(c),'pairs',sum(wp(i,gr[i]) for i in items),'vs C +',sum(s[i]=='correct'!=res['C',50][i][0] for i in items),'-',sum(s[i]!='correct'==res['C',50][i][0] for i in items),'vs T50 +',sum(s[i]=='correct'!=res['T',50][i][0] for i in items),'-',sum(s[i]!='correct'==res['T',50][i][0] for i in items));return s
clo={}
for i in items:
    P={e[:2] for e in C[i]};clo[i]=frozenset(C[i]|{inv(i,e) for e in C[i] if (e[1],e[0]) not in P})
rowp('no-check inverse fill, all',clo)
rowp('no-check inverse fill, only open',{i:clo[i] if ans(i,C[i]) is None else C[i] for i in items})
for a in 'HT':
    for q in (25,50):
        g2={}
        for i in items:
            g=res[a,q][i][2];P={e[:2] for e in g};g2[i]=frozenset(g|{inv(i,e) for e in g if (e[1],e[0]) not in P}) if ans(i,g) is None else g
        rowp(f'{a}{q} then free inverse fill if open',g2)
print('tier reply (T, Q50)',Counter((x['rank'],x['reply']) for k in '48' for x in asked['T/'+k]))
d=Counter()
for i in items:
    if (res['T',50][i][0]=='correct')!=(res['H',50][i][0]=='correct'):
        d['T' if res['T',50][i][0]=='correct' else 'H',tuple(sorted((x['rank'],x['reply']) for k in '48' for x in asked['T/'+k] if x['story']==i and x['rank']))]+=1
print('T-H differing stories by T tier replies',d)
