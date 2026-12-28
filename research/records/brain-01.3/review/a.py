from rv import *
import pickle
from collections import Counter
print("load",round(time.time()-T00,1))
t=time.time(); R={}
for s in S.values(): R[s.id]=ranks(s,{})
print("ranks s",round(time.time()-t,1))
flat={u:x for r in R.values() for u,x in r.items()}
print("claims",len(flat),"in lists",len(F["tiers"]),"tier mism",sum(F["tiers"].get(u)!=x[0] for u,x in flat.items()),"proof mism",sum(F["proof"].get(u)!=x[1] for u,x in flat.items()),"prio stories",sum(any(x[0] for x in r.values()) for r in R.values()))
O={}
for k in (4,8):
    h=sorted((u for u in flat if home[u].k==k),key=lambda u:home[u].h[u])
    O["H",k]=h;O["T",k]=sorted(h,key=lambda u:-flat[u][0]);O["W",k]=sorted(h,key=lambda u:not flat[u][1])
    for a in "HTW": print(a,k,len(h),"order mism",sum(x!=y for x,y in zip(O[a,k],F["orders"][f"{a}/{k}"])))
pickle.dump((flat,O),open("<WORK>/brain013/review/r.pkl","wb"))
# replies
c=Counter(); prior=J("run/prior.json")["rate"]
expect=set()
for a in ("H","W","T","Mix","T2","D","S","P"):
    for r in ("0","0.05","0.1"):
        expect|={f"{a}|{r}|{n}|{k}" for n in range(1 if r=="0" else 10) for k in (4,8)}
expect|={f"{a} shared {x}|0.05|{n}|{k}" for a in("T2","D") for x in("known","hidden") for n in range(10) for k in(4,8)}
print("log names equal",expect==set(L),"digest ok",dg(L)==LK["digest"])
def grp(x): return frozenset(map(tuple,x["group"])) if x["proposal"] else S[x["story"]].g[x["uid"]]
for name,log in L.items():
    arm,rate,rep,k=name.split("|"); rate=float(rate) or 0; rep=int(rep); k=int(k); sh="shared" in arm; kn=arm.endswith("known"); base=arm.split()[0]
    end=0; used=[]; mine={}
    for x in log:
        s=S[x["story"]]; g=grp(x); tr=g<=s.gold; c["story in stratum bad"]+=s.k!=k
        if x["proposal"]:
            c["proposals"]+=1; c["proposal bad"]+=dg(["74100009",s.id,sorted(map(list,g))])[:20]!=x["uid"] or {e[:2] for e in g}&{s.q,s.q[::-1]}!=set()
        A=simulated_reply(tr,story=s.id,claim=x["uid"],replica=rep,checker="A",rate=rate,shared=sh)
        c["A"]+=1; c["A mism"]+=A!=x["reply"]
        c["start bad"]+=x["start"]!=end+1; c["dup"]+=x["uid"] in used
        m=mine.setdefault(s.id,{})
        need=False
        if base=="T2": need=view(s,*state(s,{**m,g:A}))!=view(s,*state(s,m))
        if base=="D":
            G=g&s.C; lab={e[:2]:e[2] for e in s.C}
            ia=any((b,a) not in lab or TY[lab[b,a]]!=IT[TY[w]] for a,b,w in G)
            s_cue=[]
            # text alert bucket recomputed from s.text flag
            b=2*ia+s.cue[x["uid"]] if hasattr(s,"cue") else None
            if b is None:
                b=2*ia+(1 if (s.alert[x["uid"]] and not ia) else 0) if not ia else None
            if b is None:  # inverse alert: need the cue bit
                txt=[i["text"] for i in items if i["id"]==s.id][0]; bad=False
                for a,bb,w in G:
                    ok=False
                    for sp in re.split(r'(?<=[.!?])\s+',txt):
                        who=set(re.findall(r'\[([^\]]+)\]',sp)); tok=set(re.findall(r"[a-z]+(?:-[a-z]+)*",re.sub(r'\[[^\]]+\]',' ',sp).lower()))
                        if s.nm[a] in who and s.nm[bb] in who and any((w2 in tok or w2+"s" in tok) and TY[w2] in (TY[w],IT[TY[w]]) for w2 in TY): ok=True
                    bad|=not ok
                b=2+bad
            f=prior[f"{b}/{int(flat[x['uid']][0]>0)}"]
            need=(f*.05>(1-f)*.95) if A else (f*.95<(1-f)*.05)
        if not need: ap,ch,st,sec=A,1,"provisional",None
        elif end+2>25: ap,ch,st,sec=None,1,"pending",None
        else:
            sec=simulated_reply(tr,story=s.id,claim=x["uid"],replica=rep,checker="B",rate=rate,shared=sh); c["B"]+=1
            ch=2; ap,st=(None,"dependent") if kn else (A,"corroborated") if A==sec else (None,"conflict")
        c["B mism"]+=x.get("second")!=sec; c["outcome mism"]+=(x["applied"],x["end"],x["outcome"])!=(ap,end+ch,st)
        # slot rule
        if base not in "SP":
            c["slots"]+=1; h=O["H",k]
            if base=="W": want,rt=next(u for u in O["W",k] if u not in used),"W"
            else:
                pr=base in("T","T2","D") or (base=="Mix" and len(used)%5<3)
                want,rt=next(((u,"T") for u in O["T",k] if pr and flat[u][0]>0 and u not in used),(None,None))
                if want is None: want,rt=next(u for u in h if u not in used),"H"
            c["slot mism"]+=want!=x["uid"]; c["route mism"]+=rt!=x["route"]
        if ap is not None: m[g]=ap
        used.append(x["uid"]); end+=ch
    c["total not 25"]+=end!=25
print(dict(c)); print("sec",round(time.time()-T00,1))
