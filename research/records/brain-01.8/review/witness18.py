"""After the result, post hoc. A stored-row recombination, no new question. W: arm C asks (the spare question goes to a lesson slot the first one could not expose); after a dispute a lesson slot
stays only if the live observations force its value (a positive witness), plus what the gate earned. W2: only witnessed slots, always. WR: the same keeping rule on R's questions."""
import sys
sys.path[:0]=["<WORK>/brain018/run"]
from common18 import *
from metrics18 import *
from study18 import kind
P=Panel(HERE,BASE/"sealed"); R=[r for r in rows(HERE/"runs.jsonl") if r["route"]=="strict" and r["first"]=="rank" and r["second"] is None]
def keep(v,always=False):
    if not always and v["status"]!="DISPUTED": return v["served"]
    return {**{j:x for j,x in v["lesson"].items() if v["flags"].get(j)=="FORCED_IN_VIEW"},**v["candidate"]}
for r in R:
    r["serve"].update({"W":key(keep(r["arms"]["C"])),"W2":key(keep(r["arms"]["C"],True)),"WR":key(keep(r["arms"]["R"])),"CE":key({**{j:x for j,x in r["arms"]["C"]["lesson"].items() if r["arms"]["C"]["flags"].get(j)!="EXCLUDED"},**r["arms"]["C"]["candidate"]}) if r["arms"]["C"]["status"]=="DISPUTED" else r["serve"]["C"]})
out={}
g=lambda n:[r for r in R if (r["grade"]==n if n!="clean" else "clean" in r["kinds"])]
A=("N","U","V","R","E","E+","C","W","W2","WR","CE")
for n in ("mixed","wrong","clean","stress"):
    rs=g(n); c=Counter()
    for r in rs:
        for a in A:
            for x in r["serve"][a].split(",") if r["serve"][a] else ():
                j,v=x.split("="); c[a+(" right slot" if P.truth[r["episode"]][int(j)]==v else " wrong slot")]+=1
    out[n]=dict(lessons=len(rs),answers={a:dict(sum((Counter(P.score(P.said(r["episode"],r["serve"],a,"A"))) for r in rs),Counter())) for a in A},slots=dict(sorted(c.items())),questions={a:sum(len(r["arms"][a]["asked"]) for r in rs) for a in "RC"},**{k:contrast(P,rs,(x,"A"),(y,"A")) for k,x,y in (("W against R","R","W"),("W against E+","E+","W"),("W against U","U","W"))})
    for k in ("W against R","W against E+","W against U"): out[n][k]["distinct_cases"]={m:len(v) for m,v in out[n][k]["distinct_cases"].items()}
an,reg=load(BASE/"sealed/answers.json"),load(HERE/"items.json"); q={i["id"]:tuple(i["people"].index(x) for x in i["question"]) for i in reg}
E=load(HERE/"locked.json"); census={"designated":Counter(),"locked other endpoints":Counter(),"all ordered pairs":Counter()}
text=Counter()
for u,d in an.items():
    census["designated"][kind(d["{},{}".format(*q[u])])]+=1; census["all ordered pairs"].update(map(kind,d.values()))
    for x in d.values():
        if x["text"] is not None: text["direct link in the text, composition "+("same" if x["composition"]==x["text"] else "other")]+=1; text["direct link in the text, tree "+("not covering" if not x["in_tree"] else "same" if x["tree"]==x["text"] else "other")]+=1
for e in E["episodes"].values():
    census["locked other endpoints"].update(kind(an[d][f"{a},{b}"]) for d,a,b in e["seen"]["where"].values())
out["reply kinds"]={k:dict(v) for k,v in census.items()}; out["text records"]=dict(text)
# trigger on clean lessons only, where rules are right and every error is a reading error
full={n:key({j:v for j,v in enumerate(t)}) for n,t in P.truth.items()}; T={(t["episode"],t["case"],t["rules"]):t for t in rows(HERE/"tables.jsonl")}
c=Counter()
for n,cs in P.cases.items():
    for u in cs:
        t=T[n,u,full[n]]; c[("in doubt " if t["hit"]["A"] else "not in doubt ")+grade(P.gold[u],t["by"]["A"])]+=1
out["true rules: doubt against grade"]=dict(c)
m=load(HERE/"metrics.json")["true rules, moves from A"]
pan={r["id"]:r for r in rows(HERE/"panel.jsonl")}; G=load(BASE/"sealed/gold.json")["stories"]; tell=readings(HERE); cases=[]
for d in ("B","C","S","J"):
    for k,us in m[d].items():
        for u in us:
            r=Reader(tell(u),L.words,L.inverse); true=frozenset(map(tuple,G[u]["edges"])); a=r.g["A"]; b=r.g[{"B":"B","C":"A+","S":"S","J":"J"}[d]]
            cases.append(dict(readout=d,move=k,case=u,episode=G[u]["episode"],k=G[u]["k"],removed_right=len((a-b)&true),removed_wrong=len((a-b)-true),added_right=len((b-a)&true),added_wrong=len((b-a)-true)))
out["changed stories under true rules"]=cases
save(BASE/"review/witness.json",out)
for n in ("mixed","wrong","clean","stress"):
    print(n,out[n]["lessons"],{a:tuple(s.get(x,0) for x in ("right","wrong","open","accepted")) for a,s in out[n]["answers"].items()},out[n]["questions"]); print("  ",out[n]["slots"]); print("  ",{k:(out[n][k]["moves"],out[n][k]["pairs"]) for k in ("W against R","W against E+")})
print(out["reply kinds"],out["text records"],out["true rules: doubt against grade"]); print(*cases,sep="\n")
