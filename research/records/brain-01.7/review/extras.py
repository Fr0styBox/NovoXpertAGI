"""After the result, nothing is decided here: where the gains come from, which stories gave the second source, unique cases, withdrawal on disk, reading quality."""
import sys; sys.path[:0]=["<WORK>/brain017/run"]
from common17 import *
from metrics17 import answers, grade, moves
from collections import Counter, defaultdict
G=load(BASE/"sealed/gold.json"); gs=G["stories"]; gold={u:x["answer"] for u,x in gs.items()}
table={(t["episode"],t["case"],t["rules"]):t["answer"] for t in rows(HERE/"tables.jsonl")}; cases=defaultdict(list)
for s in load(HERE/"siblings.json"): cases[s["episode"]].append(s["id"])
R=[r for r in rows(HERE/"runs.jsonl") if r["checker"]=="truthful" and r["first"]=="rank" and r["second"] is None]
out=dict(split={},unique={},donors={"first":Counter(),"second":Counter()},contrasts={})
P=(("R","V"),("E","V"),("E","R"),("E+","R"),("E+","U"),("C","R"),("R","U"),("C","U"))
for g in ("mixed","wrong","clean"):
    S=[r for r in R if (r["grade"]==g if g!="clean" else "clean" in r["kinds"])]
    split,uniq,con=Counter(),defaultdict(set),{f"{x} vs {y}":[Counter(),0,defaultdict(lambda: defaultdict(list))] for x,y in P}
    for r in S:
        n=r["episode"]; A=answers(r,table,cases[n])
        for c in cases[n]:
            v,x=grade(gold[c],A["V"][c]),grade(gold[c],A["R"][c])
            if v!=x: split["answered before learning" if A["N"][c] is not None else "open before learning",v+"->"+x]+=1; uniq[v+"->"+x].add(c)
        for x,y in P:
            m=moves(gold,A[y],A[x]) if set(A[y])<=set(gold) else None; q=con[f"{x} vs {y}"]; q[0].update(m["moves"]); q[1]+=m["net"]; q[2][r["twin"]][n].append(m["net"])
        a=r["arms"]["R"]["asked"]
        if g!="clean" and a:
            t=lambda u:(gs[u.split(".")[0]]["tag"] or "prior")+(", other endpoint" if "." in u else "")
            out["donors"]["first"][t(a[0][0])]+=1
            if len(a)>1: out["donors"]["second"][t(a[1][0])]+=1
    out["split"][g]={" | ".join(k):v for k,v in split.items()}; out["unique"][g]={k:len(v) for k,v in uniq.items()}
    mean=lambda l:sum(l)/len(l)
    out["contrasts"][g]={k:dict(moves=dict(q[0]),net=q[1],pairs={t:round(mean([mean(v) for v in e.values()]),3) for t,e in q[2].items()}) for k,q in con.items()}
o,j=load(HERE/"outcome.json"),load(HERE/"jobs.json"); W=Counter()
for b in j:
    if b.endswith(".R") and len(j[b]["challenges"])>1:
        v=b[:-1]+"V"; W["branches with a second source"]+=1
        W["after withdrawal R answers as V"]+=o["ask_withdrawn"][b]["experimental"]==o["ask"][v]["experimental"]
        W["learned benefit was there before"]+=o["ask"][b]["experimental"]!=o["ask"][v]["experimental"]
        W["control copy keeps the benefit"]+=o["ask_control"][b]["experimental"]==o["ask"][b]["experimental"]
        W["other scope unchanged"]+=o["ask_withdrawn"][b]["other_rules"]==o["ask"][b]["other_rules"]!={}
out["withdrawal"]=dict(W); out["stale_before_gate"]=Counter(str(sorted(x["before_gate"]["experimental"].items())) for b,x in o["challenge"].items() if j[b]["challenges"])
st=view_of(HERE); q=Counter()
for u,x in gs.items():
    a,b=set(st(u)[0]),{tuple(e) for e in x["edges"]}; q["stories"]+=1; q["all links right"]+=a==b; q["true links"]+=len(b); q["true links read"]+=len(a&b); q["links read"]+=len(a)
out["reading"]=dict(q); lk=load(HERE/"locked.json")["episodes"]; out["endpoints_searched"]=dict(stories=sum(len(e["seen"]["searched"]) for e in lk.values()),candidates=sum(x["tried"] for e in lk.values() for x in e["seen"]["searched"].values()))
save(BASE/"review/extras.json",json.loads(json.dumps(out))); print(json.dumps(out,default=dict))
