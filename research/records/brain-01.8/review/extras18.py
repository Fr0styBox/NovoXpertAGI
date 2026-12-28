"""After the result, exploratory. Reads stored rows only."""
import sys
sys.path[:0]=["<WORK>/brain018/run"]
from common18 import *
from metrics18 import *
from policy18 import *
P=Panel(HERE,BASE/"sealed"); R=[r for r in rows(HERE/"runs.jsonl") if r["route"]=="strict" and r["first"]=="rank" and r["second"] is None]
G=load(BASE/"sealed/gold.json"); LK=load(HERE/"locked.json"); eps={e["episode"]:e for e in load(HERE/"episodes.json")}
stories,reg,ans=view_of(HERE),load(HERE/"registry.json"),load(BASE/"sealed/answers.json")
import study18
out={}
mixed=[r for r in R if r["grade"]=="mixed"]
S=lambda rs,a,d:dict(sum((Counter(P.score(P.said(r["episode"],r["serve"],a,d))) for r in rs),Counter()))
out["arm C and Cv, readouts A and D"]={g:{a:{d:S([r for r in R if (r["grade"]==g if g!="clean" else "clean" in r["kinds"])],a,d) for d in "AD"} for a in ("R","H","C","Cv")} for g in ("mixed","wrong","clean","stress")}
# Which slot did the first question expose, and was there a question that exposes the wrong one?
lines=[]
for r in mixed:
    n=r["episode"]; ep=eps[n]; t=P.truth[n]; s=LK["episodes"][n]["snapshots"][r["snapshot"]]; les={int(j):v for j,v in s["rules"].items()}
    bad=[j for j,v in les.items() if t[j]!=v]
    F=s["plan"]["first"]; pick=F["pick"]
    row=dict(episode=n,twin=r["twin"],snapshot=r["snapshot"],wrong_slot=bad,first_exposes=pick and pick["exposes"],separates=pick and pick["separates"],status=r["arms"]["R"]["status"],reading_changes_forecast=r.get("reading_changes_forecast"),eligible=len(F["eligible"]),eligible_that_expose_the_wrong_slot=sum(bad[0] in e["exposes"] for e in F["eligible"]),
             rank_of_first_that_does=next((i for i,e in enumerate(F["eligible"]) if bad[0] in e["exposes"]),None),spare={j:bool(x["pick"]) for j,x in s["plan"]["spare"].items()},C_asked=len(r["arms"]["C"]["asked"]),C_status=r["arms"]["C"]["status"],C_served=r["serve"]["C"],C_stop=r["arms"]["C"].get("stop"),wrong_slot_matters=sum(P.gold[c] is not None and P.at[n,c,key(les)]["A"]!=P.at[n,c,key({**les,bad[0]:t[bad[0]]})]["A"] for c in P.cases[n]))
    desk=desk_of(dict(ep),stories,reg); bank=s["plan"]["bank"]; sp={reg[u] for u,_ in s["receipts"]}
    rows2=[q for u in bank for q in desk.extra(u).values()]
    from routing import rule_probes
    more,ext=[],0
    for q in rows2:
        if bad[0] in desk.exposes(q,les): more.append(q.uid)
    row["other_endpoints_that_expose_the_wrong_slot"]=len(more)
    lines.append(row)
out["mixed lessons"]=lines
# Every readout: moves from A with distinct stories, true rules
out["true rules, moves"]={d:{k:len(v) for k,v in m.items()} for d,m in load(HERE/"metrics.json")["true rules, moves from A"].items()}
# Link quality
q={k:Counter() for k in ("A","B","A+","B+","J","J0","S","A2")}; tell=readings(HERE); typed=0
for u,g in G["stories"].items():
    s=tell(u); true=frozenset(map(tuple,g["edges"])); r=Reader(s,L.words,L.inverse)
    typed+=sum(L.words[w][1]!=s.sexes[b] for a,b,w in s.edges)
    for k in q: q[k].update(links=len(r.g[k]),extra=len(r.g[k]-true),missing=len(true-r.g[k]),exact_stories=r.g[k]==true)
out["links"]={k:dict(v) for k,v in q.items()}; out["links of A whose form contradicts the given form"]=typed
# M
pan=rows(HERE/"panel.jsonl"); D=[(r,d,e,x) for r in pan for d,e,x in zip(r["max_diagnostic"],r["evidence"],r["edges"])]
import math
def M(pan,D):
    two=[x for x in D if x[2]["source"][2]>1 or x[2]["target"][2]>1]
    return dict(stories=len(pan),links=len(D),stories_with_other_labels=sum(r["hard"]!=r["edges"] for r in pan),links_with_a_person_named_twice=len(two),scores_changed=sum(abs(d["score"]-d["hard_score"])>1e-6 for _,d,_,_ in D),largest_drop=round(max(d["score"]-d["hard_score"] for _,d,_,_ in D),4),anchor_or_slot_changed=sum((d["hard_anchor"],d["hard_slot"])!=(e["anchor"],e["slot"]) for _,d,e,_ in D),smallest_bound=round(min(d["bound"] for _,d,_,_ in D),4),bound_not_positive=sum(d["bound"]<=0 for _,d,_,_ in D),
      real_margin_below_bound=sum(d["hard_score"]-max(0.0,d["hard_runner_up_score"])<d["bound"]-1e-4 for _,d,_,_ in D),runner_up_changed=sum(d["runner_up"]!=d["hard_runner_up"] for _,d,_,_ in D),largest_rebuild_error=max(r["rebuilt_error"] for r in pan))
out["M"]=M(pan,D); o=rows(HERE/"old-story.jsonl"); out["M, old e5 story"]=M(o,[(r,d,e,x) for r in o for d,e,x in zip(r["max_diagnostic"],r["evidence"],r["edges"])])
save(BASE/"review/extras.json",out)
print(json.dumps({k:v for k,v in out.items() if k!="mixed lessons"},indent=0).replace("\n"," "))
for l in lines: print(l)
