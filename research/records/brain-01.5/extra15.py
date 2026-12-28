"""Looked at after the result. Exploratory. python -B extra15.py"""
import sys; sys.path[:0]=["<WORK>/brain015/run"]
from challenge15 import *
d=load(HERE/"clash-detail.json"); out={}
for t in ("natural","challenge"):
    c=[x for x in d[t] if x["clash"]]; r={}
    for name,f in (("an emitted pair contradicts itself in the pool",lambda x:any("alert_only" in q["in_policies"] for q in x["claims"])),("no such alert",lambda x:not any("alert_only" in q["in_policies"] for q in x["claims"]))):
        s=[x for x in c if f(x)]; o=lambda x,p,k: next(z for z in x["outcomes"] if (z["policy"],z["checker"])==(p,k))
        w=Counter()
        for x in s:
            for p,k in (("alert_first","right"),("alert_first","flipped"),("look_ahead","right")):
                v=with_fallback(Counter({a:b for a,b in o(x,p,k).items() if isinstance(b,(int,float))}),Counter({("right" if x["old"]==x["reference"] else "wrong"):1.0})); w[p+", "+k]+=v["right"]
            w["keep"]+=x["old"]==x["reference"]; w["accept"]+=x["new"]==x["reference"]
        r[name]=dict(clashes=len(s),stories=len({x["id"] for x in s}),kinds=Counter(x["kind"] for x in s),right_answers_at_full_coverage_else_keep={k:round(v,3) for k,v in w.items()},pool_claims=sum("difference" in q["in_policies"] for x in s for q in x["claims"]),false_pool_claims=sum("difference" in q["in_policies"] and not q["true"] for x in s for q in x["claims"]))
    pol=load(HERE/"clash-metrics.json")[t]["totals"]
    net=lambda p,k:pol[p][k]["then_keep_right"]-pol[p][k]["then_keep_wrong"]
    a,b=net("alert_first","right"),net("alert_first","flipped"); k=net("keep","right")
    r["break_even_error_rate_against_keep"]=round((a-k)/(a-b),3) if (a-k)/(a-b)<1 else "none below 1"
    r["old_or_new_cost"]={g:Counter(("new shorter" if x["new_cost"]<x["old_cost"] else "same" if x["new_cost"]==x["old_cost"] else "new longer") for x in c if x["kind"]==g) for g in sorted({x["kind"] for x in c})}
    out[t]=r
out["note"]="Exploratory, looked at after the result."
save(BASE/"review/extra.json",out); print(json.dumps(out,indent=0))
