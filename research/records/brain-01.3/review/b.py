from rv import *
import pickle
from collections import Counter,defaultdict
flat,O=pickle.load(open("<WORK>/brain013/review/r.pkl","rb"))
FL=("q1","q2","q3","future","wrong1","open1","wrong_future","open_future","pairs","false","missing","lost","exact")
def grp(x): return frozenset(map(tuple,x["group"])) if x["proposal"] else S[x["story"]].g[x["uid"]]
rm={}; dbl=set()
def row(s,rep):
    G,V=state(s,rep); k=(s.id,G,V)
    if k in rm: return rm[k]
    f=fut[s.id]; an=[view(s,G,V,tuple(q))[0] for q in (s.q,*f["queries"])]
    st=["open" if a is None else "correct" if a==t else "wrong" for a,t in zip(an,f["answers"])]
    P,Q=defaultdict(set),defaultdict(set)
    for a,b,w in G:P[a,b].add(w)
    for a,b,w in s.gold:Q[a,b].add(w)
    if any(len(v)>1 for v in P.values()): dbl.add(k)
    pr=sum(P.get(x)!=Q.get(x) for x in set(P)|set(Q))
    r=dict(q1=st[0]=="correct",q2=st[1]=="correct",q3=st[2]=="correct",future=st[1:].count("correct")/2,wrong1=st[0]=="wrong",open1=st[0]=="open",
      wrong_future=st[1:].count("wrong")/2,open_future=st[1:].count("open")/2,pairs=pr,false=len(G-s.gold),missing=len(s.gold-G),lost=len(s.gold&s.C-G),exact=pr==0)
    r={a:float(b) for a,b in r.items()}; r["an"]=an; r["st"]=st; rm[k]=r; return r
base={i:row(s,{}) for i,s in S.items()}
runs=defaultdict(lambda:defaultdict(list))
for n,l in L.items():
    a,r,p,k=n.split("|"); runs[f"{a}|{r}",int(k)][int(p)]=l
ids={k:[i for i,s in S.items() if s.k==k] for k in (4,8)}
grid={}
for (c,k),reps in runs.items():
    for q in (10,25):
        o={}
        for p,l in reps.items():
            m=defaultdict(dict)
            for x in l:
                if x["end"]<=q and x["applied"] is not None: m[x["story"]][grp(x)]=x["applied"]
            o[p]={i:row(S[i],g) for i,g in m.items()}
        grid[c,q,k]=o
n=bad=0; badl=[]
def chk(v,w,tag):
    global n,bad
    n+=1
    if abs(v-w)>.00101: bad+=1; badl.append((tag,v,w))
tot=lambda c,q,k,p,f:sum(grid[c,q,k][p].get(i,base[i])[f] for i in ids[k])
for k in (4,8):
    for f in FL: chk(sum(base[i][f] for i in ids[k]),SC["Q0"]["view"][str(k)][f],("Q0",k,f))
print("Q0 cells",n,"bad",bad); n0=n
for c,q,k in grid:
    for f in FL:
        g=grid[c,q,k]; chk(sum(tot(c,q,k,p,f) for p in g)/len(g),SC["arms"][f"{c} Q{q}"][str(k)][f],(c,q,k,f))
print("arm cells",n-n0,"bad",bad,"conditions",len(grid)); n0=n
for a,b in (("T","H"),("T","W"),("Mix","T"),("T2","T"),("D","T"),("S","T"),("P","S")):
    for k in (4,8):
        x,y=grid[a+"|0.05",25,k],grid[b+"|0.05",25,k]
        rec=SC["pairs"][f"{a}-{b} 0.05 Q25"][str(k)]
        for f in FL: chk(sum(tot(a+"|0.05",25,k,p,f)-tot(b+"|0.05",25,k,p,f) for p in x)/10,rec[f],(a,b,k,f))
        nz={f:[sum(any(x[p].get(i,base[i])[f]!=y[p].get(i,base[i])[f] for p in x) for i in ids[k])] for f in ("q1","future","wrong1")}
        A=lambda c,p:{z["uid"] for z in runs[c,k][p]}
        d=[sum(len(A(u+"|0.05",p)-A(v+"|0.05",p)) for p in x)/10 for u,v in((a,b),(b,a))]
        print(a,b,k,{f:rec[f] for f in ("q1","future","wrong1","open1","pairs")},"stories differing any rep",nz,"asked a-b,b-a",d,"stored",SC["different_checks"][f"{a}-{b} 0.05 Q25"][str(k)],"q1 rng",[min(rec["q1_by_replica"]),max(rec["q1_by_replica"])])
print("contrast cells",n-n0,"bad",bad,badl[:8],"doubled-slot states",len(dbl))
print("score digest",dg(SC)[:16], [l.strip()[:30] for l in open(B+"score.txt") if l.startswith("digest")])
# repair
z=Counter(); fo=J("sealed/future.json")
for i,f in fut.items():
    s=S[i]; g=s.gold; say={frozenset(e[:2]) for e in g}
    qs=[tuple(q) for q in f["queries"]]
    z["n"]+=2; z["q1 ans bad"]+=solve(s,g,s.q)[0]!=f["answers"][0]
    for q,a in zip(qs,f["answers"][1:]):
        z["ans bad"]+=solve(s,g,q)[0]!=a; z["stated"]+=frozenset(q) in say; z["isQ1"]+=set(q)==set(s.q); z["self"]+=q[0]==q[1]
    z["same pair"]+=set(qs[0])==set(qs[1]); z["moved"]+=f["queries"]!=fo[i]["queries"]; z["other changed"]+=f["answers"]!=fo[i]["answers"] or f["lengths"]!=fo[i]["lengths"]
    z["old ans bad"]+=any(solve(s,g,tuple(q))[0]!=a for q,a in zip(fo[i]["queries"],fo[i]["answers"][1:]))
print("repair",dict(z),"same ids",set(fut)==set(S)==set(fo))
fr=J("run/FROZEN.json"); print("sha changed",[p for p,h in fr["files"].items() if hashlib.sha256(open(B+p,"rb").read()).hexdigest()!=h])
import os
print("checker copy same",open(B+"sealed/checker.json","rb").read()==open(B+"sealed/reindexed/checker.json","rb").read(),"lock older by s",round(os.path.getmtime(B+"sealed/reindexed/future.json")-os.path.getmtime(B+"run/locked.json")))
for p in ("common13","lists13","act13"):
    print(p,[l.strip()[:110] for l in open(f"{B}run/{p}.py",encoding="utf-8") if re.search("future|SEALED|sealed|glob|open\\(",l)])
# analysis
print("--- composition, clean")
for k in (4,8):
    pr=[u for u in O["T",k] if flat[u][0]]; print(k,"tier2",sum(flat[u][0]==2 for u in pr),"tier1",sum(flat[u][0]==1 for u in pr),"stories",len({home[u].id for u in pr}),"alerted",sum(home[u].alert[u] for u in pr),"false",sum(not home[u].true[u] for u in pr),"false&alerted",sum(home[u].alert[u] and not home[u].true[u] for u in pr), "unalerted false",sum(not home[u].alert[u] and not home[u].true[u] for u in pr))
    w0=[i for i in ids[k] if base[i]["st"][0]!="correct"]
    print("  Q0 not correct",Counter(base[i]["st"][0] for i in w0),"with prio",Counter(base[i]["st"][0] for i in w0 if any(flat[u][0] for u in S[i].g)))
    print("  Q0-correct stories holding tier2:",len({home[u].id for u in pr if base[home[u].id]["st"][0]=="correct"}),"claims",sum(base[home[u].id]["st"][0]=="correct" for u in pr))
    for a in ("H","W","T","Mix"):
        l=runs[a+"|0",k][0]; m={}; cur=[]; prev=0
        for q in range(1,26):
            x=l[q-1]; s=home[x["uid"]]; m.setdefault(s.id,{})[s.g[x["uid"]]]=x["applied"]
            v=sum((row(S[i],r)["q1"]-base[i]["q1"]) for i,r in m.items()); ww=sum((row(S[i],r)["wrong1"]-base[i]["wrong1"]) for i,r in m.items()); cur.append((int(v),int(ww)))
        us=[x["uid"] for x in l]
        for Q in (10,25):
            v=us[:Q]; print("  ",a,"Q",Q,"q1gain/wrong",cur[Q-1],"stories",len({home[u].id for u in v}),"alert",sum(home[u].alert[u] for u in v),"proof",sum(flat[u][1] for u in v),"prio",sum(flat[u][0]>0 for u in v),"false",sum(not home[u].true[u] for u in v),"false in proof",sum(flat[u][1] and not home[u].true[u] for u in v))
        print("   ",a,cur)
    print("  alerted in proof",sum(home[u].alert[u] and flat[u][1] for u in O["W",k]))
print("--- T vs W, clean Q25 stories")
for k in (4,8):
    x,y=grid["T|0",25,k][0],grid["W|0",25,k][0]
    ua,ub=({z["uid"] for z in runs[c+"|0",k][0]} for c in "TW")
    for i in ids[k]:
        p,q=x.get(i,base[i]),y.get(i,base[i])
        if p["st"]!=q["st"]:
            g=S[i].g; print(i,"Q0",base[i]["st"],"T",p["st"],"W",q["st"],"T asks",[(flat[u][0],S[i].alert[u],S[i].true[u]) for u in g if u in ua],"W asks",[(flat[u][0],flat[u][1],S[i].alert[u],S[i].true[u]) for u in g if u in ub])
print("contrast by stratum x budget, T-W q1/wrong1/future/pairs")
for r in ("0","0.05","0.1"):
    for q in (10,25):
        print(r,q,{k:[SC["pairs"][f"T-W {r} Q{q}"][str(k)][f] for f in("q1","wrong1","open1","future","pairs")] for k in(4,8)},{k:SC["different_checks"][f"T-W {r} Q{q}"][str(k)] for k in(4,8)})
for a,b in(("Mix","T"),("T2","T"),("D","T")):
    for r in("0.05","0.1"): print(a,b,r,{k:SC["pairs"][f"{a}-{b} {r} Q25"][str(k)]["q1_by_replica"] for k in(4,8)})
print("second checks / 200 by k",{c+k:SC["costs"][f"{c}|0.05 Q25 {k}"].get("second checks") for c in("T2","D") for k in"48"},{c+k:SC["costs"][f"{c}|0.05 Q25 {k}"]["claims"] for c in("T","T2","D") for k in"48"})
print("wrong first replies on prio Q25",{(a,r,k):SC["exposure"]["wrong_replies_on_priority"].get(f"{a}|{r}/{k}") for a in["T"] for r in("0.05","0.1") for k in(4,8)})
print("sec",round(time.time()-T00,1))
