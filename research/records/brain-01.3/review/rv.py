import sys,json,time,hashlib,re,math
T00=time.time()
sys.path[:0]=["<WORK>/brain013/kit","<WORK>/brain01/run"]
import common as old
from pilot_tools import simulated_reply
K,_g,RULES,_p,_n=old.resources()
B="<WORK>/brain013/"
J=lambda p:json.load(open(B+p,encoding="utf-8"))
def dg(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
items=J("run/items.json"); panel={}
for l in open(B+"run/panel.jsonl",encoding="utf-8"):
    r=json.loads(l); assert r["id"] not in panel; panel[r["id"]]=r
gold0=J("sealed/checker.json"); fut=J("sealed/reindexed/future.json")
TY={w:v[0] for w,v in K.LEXICON.items()}; IT=K.INVERSE_TYPE
class St: pass
S={}; home={}
def inv(s,e): return (e[1],e[0],K.inverse_word(e[2],s.sex[e[0]]))
def cls(s,e):
    f=inv(s,e); return frozenset((e,f)) if inv(s,f)==e else frozenset((e,))
for it in items:
    s=St(); s.id=it["id"]; s.k=it["k"]; s.nm=list(it["genders"]); s.sex=[it["genders"][n] for n in s.nm]
    s.q=tuple(s.nm.index(x) for x in it["question"])
    p=panel[s.id]; s.C=frozenset(map(tuple,p["edges"])); mg={tuple(e):m for e,m in zip(p["edges"],p["margins"])}
    s.gold=frozenset((s.nm.index(a),s.nm.index(b),w) for a,w,b in gold0[s.id])
    sent=[]
    for sp in re.split(r'(?<=[.!?])\s+',it["text"]):
        who={s.nm.index(w) for w in re.findall(r'\[([^\]]+)\]',sp) if w in s.nm}
        tok=set(re.findall(r"[a-z]+(?:-[a-z]+)*",re.sub(r'\[[^\]]+\]',' ',sp).lower()))
        sent.append((who,{t for w,t in TY.items() if w in tok or w+"s" in tok}))
    lab={e[:2]:e[2] for e in s.C}; assert len(lab)==len(s.C)
    s.g={}; s.h={}; s.alert={}
    for e in s.C:
        g=cls(s,e); u=dg(["74100009",s.id,sorted(map(list,g))])[:20]; s.g[u]=g; home[u]=s
    for u,g in s.g.items():
        al=False
        for a,b,w in g&s.C:
            r=lab.get((b,a)); t=TY[w]
            if r is None or TY[r]!=IT[t]: al=True
            if not any(a in who and b in who and (t in ts or IT[t] in ts) for who,ts in sent): al=True
        s.alert[u]=al; s.h[u]=(0 if al else 1,min(mg[e] for e in g&s.C),dg(["brain-01.2-fixed",u]))
    s.true={u:g<=s.gold for u,g in s.g.items()}
    s.memo={}; S[s.id]=s
def state(s,rep):
    """rep: {group:bool}"""
    G=set(s.C); veto=set()
    for g,r in rep.items():
        if not r: G-=g; veto|=g
    ys=set().union(*[g for g,r in rep.items() if r]) if rep else set()
    sl={e[:2] for e in ys}
    return frozenset({e for e in G if e[:2] not in sl}|ys),frozenset(veto)
def rev(s,G,V):
    sl={e[:2] for e in G}
    return frozenset(f for e in G for f in [inv(s,e)] if f[:2] not in sl and inv(s,f)==e and f not in V)
def solve(s,G,q):
    k=(G,q)
    if k not in s.memo:
        o=K.solve(sorted(G),*q,RULES); s.memo[k]=(o["answer"],o["status"])
    return s.memo[k]
def view(s,G,V,q=None):
    q=q or s.q; a=solve(s,G,q)
    if a[0] is None:
        m=rev(s,G,V)
        if m: a=solve(s,G|m,q)
    return a
def minproof(s,G):
    """leaf edges of every cheapest derivation: own closure, then walk down the tight splits"""
    D={e:1 for e in G}
    ch=True
    while ch:
        ch=False; by={}
        for (a,b,w),c in D.items(): by.setdefault(a,[]).append((b,w,c))
        for (a,b,w),c in list(D.items()):
            for d,x,c2 in by.get(b,()):
                if d!=a:
                    r=K.compose(w,x,RULES)
                    if r and D.get((a,d,r),1e9)>c+c2: D[a,d,r]=c+c2; ch=True
    c=[e for e in D if e[:2]==s.q]
    if not c: return frozenset(),None
    m=min(D[e] for e in c); todo=[e for e in c if D[e]==m]; ans=todo[0][2] if len(todo)==1 else None
    seen=set(todo); leaf=set(); out={}; into={}
    for e in D: out.setdefault(e[0],[]).append(e); into.setdefault(e[1],[]).append(e)
    while todo:
        n=todo.pop()
        if D[n]==1: leaf.add(n); continue
        for l in out[n[0]]:
            if l[1]==n[1]: continue
            for r in out.get(l[1],()):
                if r[1]==n[1] and D[l]+D[r]==D[n] and K.compose(l[2],r[2],RULES)==n[2]:
                    for x in (l,r):
                        if x not in seen: seen.add(x); todo.append(x)
    return frozenset(leaf),ans
def ranks(s,rep):
    G,V=state(s,rep); now=view(s,G,V)[0]
    leaf,a=minproof(s,G)
    if a is None: leaf=leaf|minproof(s,G|rev(s,G,V))[0]
    t={}
    for u,g in s.g.items():
        if g in rep or not g&G: continue
        no=view(s,*state(s,{**rep,g:False}))[0]; yes=view(s,*state(s,{**rep,g:True}))[0]
        ins=bool(g&leaf)
        t[u]=(2 if now is not None and no not in (None,now) and ins else 1 if now is None and (no or yes) else 0, ins)
    return t
LK=J("run/locked.json"); L=LK["logs"]; F=J("run/lists.json"); SC=J("run/scores.json")
