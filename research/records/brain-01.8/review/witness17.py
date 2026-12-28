"""After the result, post hoc. The witness rule W on the stored rows of 01.7 (a panel seen before), and on the wrong-checker histories of 01.8, which are played again because arm C was not stored there."""
import sys
sys.path[:0]=["<WORK>/brain018/run"]
from common18 import *
from metrics18 import *
from policy18 import *
import study17_lessons as base
from study18 import strict
def keep(v):
    if v["status"]!="DISPUTED": return v["served"]
    f={int(j):x for j,x in v["flags"].items()}
    return {**{int(j):x for j,x in v["lesson"].items() if f.get(int(j))=="FORCED_IN_VIEW"},**{int(j):x for j,x in v["candidate"].items()}}
out={}
F=Path("<WORK>/brain017/run"); G=load("<WORK>/brain017/sealed/gold.json"); gold={u:x["answer"] for u,x in G["stories"].items() if x["role"]=="sibling"}
at,cs={},defaultdict(set)
for t in rows(F/"tables.jsonl"): at[t["episode"],t["case"],t["rules"]]=t["answer"]; cs[t["episode"]].add(t["case"])
old=defaultdict(lambda:defaultdict(Counter)); asked=defaultdict(Counter); pairs=defaultdict(lambda:defaultdict(list))
for r in rows(F/"runs.jsonl"):
    if r["checker"]!="truthful" or r["first"]!="rank" or r["second"] is not None: continue
    g="clean" if "clean" in r["kinds"] else r["grade"]; a=r["arms"]
    s={"U":a["U"]["lesson"],"V":a["V"]["served"],"R":a["R"]["served"],"E+":spare_only(a["R"],a["R"]["candidate"]),"C":a["C"]["served"],"W":keep(a["C"])}
    n=Counter()
    for k,x in s.items():
        for c in cs[r["episode"]]:
            y=grade(gold[c],at[r["episode"],c,key(x)]); old[g][k][y]+=1; n[k]+=value(y)
    pairs[g][str(r["twin"])].append(n["W"]-n["E+"])
    asked[g].update({k:len(a[k]["asked"]) for k in "RC"})
out["01.7 rows"]={g:dict(answers={k:dict(v) for k,v in d.items()},questions=dict(asked[g]),W_minus_E_plus_by_pair={t:round(mean(v),2) for t,v in sorted(pairs[g].items())}) for g,d in old.items()}
P=Panel(HERE,BASE/"sealed"); eps,LK=load(HERE/"episodes.json"),load(HERE/"locked.json"); stories,reg,ans=view_of(HERE),load(HERE/"registry.json"),load(BASE/"sealed/answers.json")
memo={}
def pts(n,x):
    k=n,key(x)
    if k not in memo:
        c=Counter(grade(P.gold[u],P.at[n,u,key(x)]["A"]) for u in P.cases[n]); memo[k]=c["right"]-c["wrong"]-c["accepted"]
    return memo[k]
acc=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
for ep in eps:
    n,t=ep["episode"],P.truth[ep["episode"]]; desk=desk_of(ep,stories,reg,ep["stress"]); true=desk.W.index(tuple(t))
    for u in [*ep["menu"],*ep["unscreened"]]: desk.extra(u)
    def good(u):
        d,a,b=desk.where[u] if u in desk.where else (u,*stories(u)[1]); return strict(ans[d][f"{a},{b}"])
    says=lambda u,i: good(u) if i is None else desk.find(u).ans[i]
    for s in [*LK["episodes"][n]["snapshots"].values(),*LK["stress"][n]["snapshots"].values()]:
        if not s["rules"]: continue
        les={int(j):v for j,v in s["rules"].items()}; bad=sum(t[j]!=v for j,v in les.items())
        g="stress" if s.get("grade")=="stress" else "clean" if "clean" in s["kinds"] else "mixed" if 0<bad<len(les) else None
        if not g: continue
        F_=[None,*(i for i in range(len(desk.W)) if i!=true)]
        for i,j in product(F_,F_):
            v=base.play(desk,s,s["plan"]["bank"],s["plan"]["first"]["pick"],lambda u,stage:says(u,i if stage==1 else j))
            kind_="both true" if i is None and j is None else "first false" if j is None else "second false" if i is None else "both from one false world" if i==j else "from two false worlds"
            for k,x in (("U",v["U"]["view"]["lesson"]),("V",v["V"]["view"]["served"]),("R",v["R"]["view"]["served"]),("E+",spare_only(v["R"]["view"],v["R"]["view"]["candidate"])),("C",v["C"]["view"]["served"]),("W",keep(v["C"]["view"])),("N",{})):
                acc[g][kind_][k,s["id"]].append(pts(n,x))
tab={g:{k:{a:round(sum(mean(v) for (b,_),v in d.items() if b==a),2) for a in ("N","U","V","R","E+","C","W")} for k,d in x.items()} for g,x in acc.items()}
p=.05
for g,x in tab.items():
    x["common 5 %"]={a:round((1-p)*x["both true"][a]+p*x["both from one false world"][a],2) for a in x["both true"]}
    allp={a:round(sum(mean([y for k in ("both from one false world","from two false worlds") for y in acc[g][k][a,s]]) for s in {b for _,b in acc[g]["both true"]}),4) for a in x["both true"]}
    x["independent 5 %"]={a:round((1-p)**2*x["both true"][a]+p*(1-p)*(x["first false"][a]+x["second false"][a])+p*p*allp[a],2) for a in x["both true"]}
out["01.8 wrong checkers, readout A, right minus wrong minus accepted"]=tab
save(BASE/"review/witness-old-and-noise.json",out)
for g,d in out["01.7 rows"].items(): print(g,{k:tuple(v.get(x,0) for x in ("right","wrong","open","accepted")) for k,v in d["answers"].items()},d["questions"],d["W_minus_E_plus_by_pair"])
for g,x in tab.items():
    print(g)
    for k,v in x.items(): print("   ",k,v)
