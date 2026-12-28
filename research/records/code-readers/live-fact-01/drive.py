import json, subprocess, sys, shutil, hashlib
from pathlib import Path
W=Path(__file__).parent; PY=sys.executable; sys.path[:0]=[str(W)]
from common import J, S, observe, World
IND=Path(r"<WORK>\induce01"); sys.path.append(str(IND))
import importlib.util
sp=importlib.util.spec_from_file_location("ind_run",IND/"run.py"); ir=importlib.util.module_from_spec(sp); sp.loader.exec_module(ir)
def g(cmd,d,*a,cfg="cfg.json"):
    r=subprocess.run([PY,"-B",str(W/"graph.py"),cmd,str(d/"w.sqlite"),str(d/cfg),*map(str,a)],capture_output=True,text=True)
    if r.returncode: raise SystemExit(r.stderr[-1500:])
    return json.loads(r.stdout)
raw=J(W/"readings.json"); REQ={"H1":1,"H2":2}; out=[]
(W/"FROZEN.sha256").write_text("".join(f"{hashlib.sha256((W/f).read_bytes()).hexdigest()}  {f}\n" for f in ("readings.json","graph.py","context_projection.py","induce.py","oracle.py","policy.py")),newline="\n")
def make(tag,seed,var,h,reading=None):
    d=W/"scopes"/tag; d.mkdir(parents=True); fields,v=ir.VARIANTS[var]
    S(d/"oracle.json",{"identity":[fields[0],fields[REQ[h]]]})
    S(d/"cfg.json",dict(project="proj-"+tag,req=1,source=ir.source(fields,v),fields=list(fields),reading=reading or raw[f"{seed}-{var}"],oracle=str(d/"oracle.json")))
    return d
def copy(d,name): 
    e=d.parent/(d.name+"-"+name); shutil.copytree(d,e); return e
def full(d,recover=False):
    log=[g("init",d)]
    if log[0]["init"]!="ok": return log
    for i in range(4):
        p=g("plan",d); log.append(p)
        if p["plan"]!="committed": break
        if recover and i==1:                 # worker is gone before the answer; two fresh workers look at storage
            asked=len((d/"oracle.json.log").read_text().split("\n"))-1
            a,b=g("plan",d),g("plan",d); log.append({"recovery":a["plan"],"same_id":a["id"]==b["id"]==p["id"],"spent_unchanged":a["spent"]==b["spent"]==p["spent"],"oracle_requests_before_answer":asked})
        log.append(g("answer",d))
        if i==1 and recover: copy(d,"midway")
    log.append(g("candidate",d)); return log
n=0
for seed in (22201,22202):
    for var in ("base","renamed"):
        for h in ("H1","H2"):
            d=make(f"p{n}",seed,var,h); n+=1
            r=dict(tag=d.name,seed=seed,variant=var,history=h)
            before=copy_before=None
            g_init=None; r["log"]=full(d,True); r["after"]=g("consume",d)
            r["oracle_requests"]=len((d/"oracle.json.log").read_text().split("\n"))-1
            out.append(r)
# product before: same reading and lesson, no candidate in store
for r in out:
    if r["variant"]!="base": continue
    d=make(r["tag"]+"-before",r["seed"],"base",r["history"]); g("init",d); r["before"]=g("consume",d)
S(W/"previews.json",[{k:r[k] for k in ("tag","after")} for r in out])
(W/"PREVIEWS.sha256").write_text(hashlib.sha256((W/"previews.json").read_bytes()).hexdigest()+"  previews.json\n",newline="\n")
# independent scoring, after the previews are frozen
for r in out:
    c=J(W/"scopes"/r["tag"]/"cfg.json"); f=c["fields"]; idn=J(c["oracle"])["identity"]; m=r["after"]["missing_role"]; good=True
    for base,rev in (("s-",1),("t-",-1)):
        a={x:f"{base}{i}" for i,x in enumerate(f)}; rows=[a,dict(a,**({f[m]:a[f[m]]+"'"} if m is not None else {}))][::rev]
        good&=len(observe(c["source"],rows)[0])==1 and any(rows[0][x]!=rows[1][x] for x in idn)
    r["score"]={"probe_correct":m is not None and good,"role_correct":m==REQ[r["history"]],"fresh_pairs":2}
# controls on copies of the finished base scopes
for r in out:
    if r["variant"]!="base": continue
    d=W/"scopes"/r["tag"]; ctl={}
    last=r["after"]["spent"]-1
    e=copy(d,"withdraw"); w=g("withdraw",e,last); s=g("consume",e); pl=g("plan",e); cd=g("candidate",e)
    ctl["decisive_answer_withdrawn"]=dict(w,status=s["status"],live=s["candidate_live"],unrelated_kept=s["unrelated_kept"],spent=s["spent"],replan=pl["plan"],new_candidate=cd["candidate"],oracle_requests=len((e/"oracle.json.log").read_text().split("\n"))-1)
    # clean rebuild: new journal, same charges, surviving evidence only
    q=d.parent/(d.name+"-clean"); q.mkdir(); [shutil.copy(d/x,q/x) for x in ("cfg.json","oracle.json")]; g("init",q)
    with World(d/"w.sqlite") as A, World(q/"w.sqlite") as B:
        from core.orchestration.world import Key
        for key,kind,sc,pay in A._db.execute("SELECT key,kind,scope,payload FROM records WHERE origin IN ('planner','experimental-oracle')").fetchall():
            k=json.loads(key)
            if k[1]=="experimental-oracle" and k[3]==f"o{last}": continue
            B.admit(Key(*k),kind,sc,json.loads(pay),{"provider":"rebuild"})
    qs=g("consume",q); same=("rivals","candidate_live","missing_role","spent","status","normal_consumer","unrelated_kept"); ctl["matches_clean_rebuild"]=all(qs[k]==s[k] for k in same)
    if last==2:
        e=copy(d,"other"); g("withdraw",e,1); a=g("consume",e); g("candidate",e); b=g("consume",e)
        ctl["non_decisive_answer_withdrawn"]=dict(old_record_live=a["candidate_live"],reissued_live=b["candidate_live"],role=b["missing_role"],independent_supports=b["supports"])
    e=copy(d,"conflict"); g("contradict",e); s=g("consume",e); ctl["contradiction"]=[s["status"],s["candidate_live"],g("plan",e)["plan"]]
    e=copy(d,"noreading"); g("drop_reading",e); s=g("consume",e); ctl["reading_withdrawn"]=[s["status"],s["candidate_live"]]
    cut=json.loads(json.dumps(raw[f"{r['seed']}-base"])); cut["reading"]["bindings"]=[b for b in cut["reading"]["bindings"] if not b["relation"].startswith("component_")]
    e=make(r["tag"]+"-cut",r["seed"],"base",r["history"],cut); i=g("init",e); ctl["ergt_relation_removed"]=[i["init"],g("plan",e)["plan"]]
    mid=J(d/"cfg.json")
    for name,ch in (("wrong_project",{"project":"proj-other"}),("edited_source",{"source":mid["source"]+"# edited\n"}),("new_requirement_version",{"req":2}),("unknown_mapping",None)):
        x=dict(mid,**ch) if ch else dict(mid)
        if name=="unknown_mapping": x["fields"]=[mid["fields"][0],mid["fields"][1],"unmapped"]
        S(d/f"{name}.json",x); s=g("consume",d,cfg=f"{name}.json"); ctl[name]={"live":s["candidate_live"]}
    if last==2: s=g("consume",W/"scopes"/(r["tag"]+"-midway")); ctl["decisive_answer_withheld"]=[s["status"],s["candidate_live"]]
    r["controls"]=ctl
S(W/"result.json",out)
for r in out:
    a=r["after"]; print(r["seed"],r["variant"],r["history"],"spent",a["spent"],"oracle",r["oracle_requests"],"rivals",a["rivals"],"role",a["missing_role"],"live",a["candidate_live"],"ns",a["namespace_fact_true_in_rivals"],a["normal_consumer"],r["score"])
    print("   rec",[x for x in r["log"] if "recovery" in x])
    if "controls" in r: print("   before",r["before"]["normal_consumer"]); print("   ",json.dumps(r["controls"]))
