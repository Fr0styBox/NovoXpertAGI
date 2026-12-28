"""Own solver, own proof back-tracing, own gate and rankers. Imports nothing from the experiment."""
import csv,json,re,hashlib,ast
from itertools import product
from fractions import Fraction
from collections import Counter,defaultdict
B="<WORK>/brain014/"
def load(f): return json.load(open(B+f,encoding='utf8'))
def lines(f): return [json.loads(l) for l in open(B+f,encoding='utf8')]
# constants only, read out of the source text with ast
src=open("<WORK>/brain01/engine/src/ergt/nt3/kinship.py",encoding='utf8').read()
C={}
for n in ast.parse(src).body:
    if isinstance(n,(ast.Assign,ast.AnnAssign)):
        t=n.target if isinstance(n,ast.AnnAssign) else n.targets[0]
        if t.id in('LEXICON','INVERSE_TYPE'): C[t.id]=ast.literal_eval(n.value)
LEX,INV=C['LEXICON'],C['INVERSE_TYPE']; WORD={v:k for k,v in LEX.items()}
fix=lambda w:'niece' if w=='neice' else w
def table():
    T={}; steps=0
    csv.field_size_limit(10**8)
    for r in csv.DictReader(open("<NT3_HOME>/data/nt3/train.csv",encoding='utf8')):
        for st in ast.literal_eval(r['proof_state']):
            for h,b in st.items():
                k=(LEX[fix(b[0][1])][0],LEX[fix(b[1][1])][0]); v=LEX[fix(h[1])][0]; steps+=1
                assert T.setdefault(k,v)==v
    return T,steps
T,STEPS=table()
SLOT=[]; _d=set()
for k in sorted(T):
    if k in _d: continue
    p=(INV[k[1]],INV[k[0]]); c=[k]+([p] if p in T and p!=k else [])
    if len(c)==2: assert T[p]==INV[T[k]]
    _d|=set(c); SLOT.append(c)
def fill(s,v): return {k:(v if i==0 else INV[v]) for i,k in enumerate(SLOT[s])}
def partial(pair):
    h={k for s in pair for k in SLOT[s]}; return {k:v for k,v in T.items() if k not in h}
def tab(pair,rules):
    t=partial(pair)
    for j,v in rules.items(): t.update(fill(pair[int(j)],v))
    return t
def closure(edges,t):
    """level by level: every node (a,b,word) gets its true minimum cost"""
    cost={}; lev=defaultdict(list)
    for a,b,w in edges:
        if a!=b and (a,b,w) not in cost: cost[a,b,w]=1; lev[1].append((a,b,w))
    n,top=2,1
    while n<=2*top:
        new=set()
        for i in range(1,n):
            L,R=lev.get(i),lev.get(n-i)
            if not L or not R: continue
            by=defaultdict(list)
            for x in R: by[x[0]].append(x)
            for a,b,w in L:
                for _,c,v in by.get(b,()):
                    if c==a: continue
                    r=t.get((LEX[w][0],LEX[v][0]))
                    if r:
                        x=(a,c,WORD[r,LEX[v][1]])
                        if x not in cost: new.add(x)
        for x in new: cost[x]=n; lev[n].append(x)
        if new: top=n
        n+=1
    return cost
def terms(edges,q,t):
    return {w:c for (a,b,w),c in closure(edges,t).items() if (a,b)==tuple(q)}
def answer(edges,q,t,full=False):
    f=terms(edges,q,t)
    if not f: return (None,'no_path') if full else None
    m=min(f.values()); w=[x for x in f if f[x]==m]
    r=(w[0],'answered') if len(w)==1 else (None,'tie')
    return r if full else r[0]
def forecast(edges,q,pair,vals):
    t=tab(pair,dict(enumerate(vals))); cost=closure(edges,t)
    f={w:c for (a,b,w),c in cost.items() if (a,b)==tuple(q)}
    if not f: return None,frozenset()
    m=min(f.values()); w=[x for x in f if f[x]==m]
    if len(w)>1: return None,frozenset()
    where={k:j for j,s in enumerate(pair) for k in SLOT[s]}
    out=defaultdict(list)
    for x in cost: out[x[0]].append(x)
    todo=[(q[0],q[1],w[0])]; seen=set(); used=set()
    while todo:
        x=todo.pop()
        if x in seen: continue
        seen.add(x); n=cost[x]
        if n==1: continue
        ok=0
        for y in out[x[0]]:
            for v in LEX:
                z=(y[1],x[1],v)
                if z in cost and cost[y]+cost[z]==n:
                    k=(LEX[y[2]][0],LEX[v][0]); r=t.get(k)
                    if r and WORD[r,LEX[v][1]]==x[2]:
                        ok=1; todo+= [y,z]
                        if k in where: used.add(where[k])
        assert ok
    return w[0],frozenset(used)
class Gate:
    def __init__(s,domains,F,strict=False):
        s.W=list(product(*domains)); s.n=range(len(domains))
        s.F={u:[((a or '#none') if strict else a,sl) for a,sl in f] for u,f in F.items()}
    def near(s,i,j): return [k for k,w in enumerate(s.W) if w[j]!=s.W[i][j] and all(w[m]==s.W[i][m] for m in s.n if m!=j)]
    def state(s,obs,trace=True):
        al=[i for i in range(len(s.W)) if all(s.F[u][i][0] in(None,y) for u,y in obs)]
        r=dict(alive=al,conflict=not al,unique={},support={},rules={})
        if not al: return r
        for j in s.n:
            v={s.W[i][j] for i in al}
            if len(v)>1: continue
            r['unique'][j]=v=v.pop()
            S=[]
            for u,y in obs:
                if all(s.F[u][i][0]==y and (not trace or j in s.F[u][i][1]) and any(s.F[u][k][0] not in(None,y) for k in s.near(i,j)) for i in al): S.append(u)
            r['support'][j]=sorted(S)
            if len(S)>1: r['rules'][j]=v
        return r
    @staticmethod
    def cold(st): return {j:v for j,v in st['unique'].items() if st['support'][j]}
    def rank(s,obs,menu,policy,risk={},salt='brain-014-v1'):
        obs=tuple(obs); b=s.state(obs); al=b['alive']
        if not al or len(b['rules'])==len(s.n) or not menu: return None,{},None
        pr=(lambda x:x['rules']) if obs else s.cold
        pb=s.state(obs,False); n=len(al)
        cover={u:{j for j in s.n if j not in b['rules'] and any(s.F[u][i][0] is not None and j in s.F[u][i][1] for i in al)} for u in menu}
        sc={}
        for u in menu:
            c=Counter(s.F[u][i][0] for i in al if s.F[u][i][0] is not None); K=sum(c.values())
            x=dict(split=sum(a*(K-a) for a in c.values())/(n*(n-1)) if n>1 else 0.,trace=0.,admission=0.,forecast=0.,path=len(cover[u]))
            for a,m in sorted(c.items()):
                x['forecast']+=m/n*len(set(pr(s.state(obs+((u,a),),False)))-set(pr(pb)))
                for j in set(pr(s.state(obs+((u,a),))))-set(pr(b)):
                    x['admission']+=m/n; x['trace']+=m/n*(1+sum(j in cover[v] for v in menu if v!=u)/max(1,len(menu)-1))
            x['risk_trace']=(1-risk.get(u,0))*x['trace']; sc[u]=x
        use=policy
        if policy in('trace','admission','risk_trace','forecast') and not any(x[policy]>0 for x in sc.values()): use='split'
        best=min(menu,key=lambda u:(-sc[u][use],tie(salt,u),u))
        return (best if sc[best][use]>0 else None),sc,use
    def R(s,obs,menu,solve,salt='brain-014-v1'):
        obs=tuple(obs); fb,sc,_=s.rank(obs,menu,'trace',salt=salt)
        if not sc: return None,'stop',{}
        b=s.state(obs); pr=(lambda x:x['rules']) if obs else s.cold
        old={u:solve(u,pr(b)) for u in menu}; V={}
        for u in menu:
            c=Counter(s.F[u][i][0] for i in b['alive']); c.pop(None,None); V[u]=Fraction()
            for a,m in c.items():
                st=s.state(obs+((u,a),)); add=set(pr(st))-set(pr(b)); g=0
                for v in menu:
                    if v==u: continue
                    y=solve(v,pr(st))
                    if old[v] is None:
                        g+= bool(y is not None and add and all(s.F[v][i][0]==y for i in st['alive']))
                    elif y!=old[v]: g-=1
                V[u]+=Fraction(m*g,len(b['alive']))
        best=min(menu,key=lambda u:(-V[u],tie(salt,u),u))
        return (best,'shadow',V) if V[best]>0 else (fb,'fallback_original',V)
def tie(salt,u): return hashlib.sha256((salt+'|'+u).encode()).hexdigest()
def digest(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
