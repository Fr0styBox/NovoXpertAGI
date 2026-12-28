"""Live graph over the existing world journal. Every conclusion is recomputed from active records."""
import sys, os, json, subprocess
from itertools import combinations
from common import *
from induce import Observation
from context_projection import decide
S_=frozenset; O="project-owner"; EXP="experimental-oracle"
def K(store,rec,rev=1): return Key(O,store,"private/live/1",rec,rev)
def rows_for(fields,changed,base):
    a={f:f"{base}{i}" for i,f in enumerate(fields)}
    return [a,{f:(a[f]+"'" if i in changed else a[f]) for i,f in enumerate(fields)}]
def d3_lattice(obs):
    """The declared D3 space: field subset x position x lifetime; one fresh call per pair."""
    out=[]
    for n in range(4):
        for k in combinations(range(3),n):
            for pos in (False,True):
                for scope in ("call","process"):
                    if all((pos or bool(set(k)&set(o["changed"])))==o["required_both"] for o in obs): out.append((k,pos,scope))
    return out

def view(w):
    recs=w.project(O)["records"]; by={}
    for r in recs: by.setdefault(r["origin"],[]).append(r)
    one=lambda s:by.get(s,[None])[0]
    obs=sorted(by.get(EXP,[]),key=lambda r:r["payload"]["n"])
    dec=sorted(by.get("planner",[]),key=lambda r:r["payload"]["n"])
    floors=w._db.execute("SELECT COUNT(*) FROM floors WHERE origin=?",(EXP,)).fetchone()[0]
    return dict(scope=one("scope"),reading=one("reading"),obs=obs,dec=dec,cand=one("induction"),active={r["key"] for r in recs},withdrawn=floors>0)

def conclude(v):
    """Pure function of active records and charges."""
    if v["scope"] is None or v["reading"] is None: return dict(status="blocked_reading",rivals=0,missing=None,question=None)
    ob=[r["payload"] for r in v["obs"]]; seen={}
    for o in ob:
        k=tuple(o["changed"])
        if seen.setdefault(k,o["required_both"])!=o["required_both"]: return dict(status="conflict",rivals=0,missing=None,question=None)
    spent=len(v["dec"]); D=lambda q:decide(3,S_([0]),[Observation(S_(o["changed"]),o["executed_both"],o["required_both"]) for o in q],checks_spent=spent,allowed_roles=(1,2))
    r=D(ob); m=r.proposed_missing; lat=d3_lattice(ob)
    if m is not None and not all(set(k)-{0}=={m} and not pos for k,pos,_ in lat): return dict(status="d3_rival_disagrees",rivals=r.rival_count,missing=None,question=None)
    sup=[]
    if m is not None:
        for n in range(1,len(ob)+1):
            for idx in combinations(range(len(ob)),n):
                if any(set(s)<=set(idx) for s in sup): continue
                if D([ob[i] for i in idx]).proposed_missing==m: sup.append(idx)
    return dict(status=r.status,rivals=r.rival_count,possible_missing=[list(p) for p in r.possible_missing],missing=m,question=r.question,
                d3_rivals=len(lat),supports=[[v["obs"][i]["key"] for i in s] for s in sup])

def pending(v):
    done={r["payload"]["decision"] for r in v["obs"]}
    return [d for d in v["dec"] if d["key"] not in done and not d["payload"].get("closed")]

def init(db,cfg):
    c=J(cfg); src=c["source"]; f=c["fields"]
    raw=c["reading"]; ev,info=event("d3",src,raw,[{f[0]:1,f[1]:"a",f[2]:"x"},{f[0]:1,f[1]:"b",f[2]:"x"},{f[0]:2,f[1]:"a",f[2]:"y"}])
    ok=ev.usable and ev.attrs["effect"]=="keep_unseen" and len(ev.attrs["key_fields"])==1
    with World(db) as w:
        w.admit(Key(O,"owner-notes","private/note/1","unrelated",1),"observation","other",{"note":"keep"},{"provider":"owner"})
        if not ok: return print(json.dumps({"init":"blocked","admission":info["admission"]}))
        key=ev.attrs["key_fields"][0]; roles=[key]+[x for x in f if x!=key]
        rel=[{"id":digest([b["head"],b["relation"],b["tail"],b["span"]]),"relation":b["relation"]} for b in raw["reading"]["bindings"] if b["relation"] in ("component_0","guards_unseen")]
        w.admit(K("scope","s"),"observation",c["project"],{"project":c["project"],"source":digest(src),"requirement_version":c["req"],"profile":PROFILE,"roles":roles},{"provider":"local"})
        w.admit(K("reading","r"),"observation",c["project"],{"reading":digest(raw["reading"]),"relations":rel,"key_roles":[0],"effect":ev.attrs["effect"],"event":ev.digest},{"provider":"ergt","reader":raw["reader"]})
    print(json.dumps({"init":"ok","admission":info["admission"]}))

def plan(db,cfg):
    """Commit the next decision, if any, before any answer is requested. Idempotent."""
    c=J(cfg)
    with World(db) as w:
        v=view(w); p=pending(v)
        if p: return print(json.dumps({"plan":"recovered_pending","id":p[0]["key"],"spent":len(v["dec"])}))
        n=len(v["dec"])
        if v["reading"] is None: return print(json.dumps({"plan":"blocked_reading"}))
        if n==0: roles=[1,2]; r={"status":"initial"}
        else:
            r=conclude(v)
            if v["withdrawn"] and r["missing"] is None: return print(json.dumps({"plan":"held_after_withdrawal","spent":n}))
            if r["question"] is None: return print(json.dumps({"plan":"none","status":r["status"],"spent":n}))
            roles=[r["question"]]
        assert n<3
        key=K("planner",f"d{n}")
        w.admit(key,"decision",c["project"],{"n":n,"changed":roles,"parents":[v["scope"]["key"],v["reading"]["key"],*[o["key"] for o in v["obs"]]],"rivals_before":r.get("rivals"),"spent_after":n+1,"left":2-n},{"provider":"local-planner"})
        print(json.dumps({"plan":"committed","id":key.text,"changed":roles,"spent":n+1}))

def answer(db,cfg):
    c=J(cfg)
    with World(db) as w:
        p=pending(view(w))
        if not p: return print(json.dumps({"answer":"nothing_pending"}))
        d=p[0]; ch=d["payload"]["changed"]; roles=view(w)["scope"]["payload"]["roles"]; rows=rows_for(roles,set(ch),f"c{d['payload']['n']}-")
        kept=len(observe(c["source"],rows)[0])==2
        req=json.loads(subprocess.run([PY,"-I","-B",str(W/"oracle.py"),c["oracle"]],input=json.dumps({"id":d["key"],"rows":rows}),capture_output=True,text=True,timeout=30,check=True).stdout)
        w.admit(K(EXP,f"o{d['payload']['n']}"),"observation",c["project"],{"n":d["payload"]["n"],"decision":d["key"],"changed":ch,"executed_both":kept,"required_both":req},{"provider":EXP,"evidence_class":"synthetic"})
        print(json.dumps({"answer":req,"executed_both":kept,"changed":ch}))

def candidate(db,cfg):
    """Store the conclusion with exact dependencies; a new revision if its support changed."""
    c=J(cfg)
    with World(db) as w:
        v=view(w); r=conclude(v)
        if r["missing"] is None: return print(json.dumps({"candidate":None,"status":r["status"]}))
        if v["cand"] and set(v["cand"]["payload"]["deps"])<=v["active"]: return print(json.dumps({"candidate":"already_active"}))
        rev=(v["cand"]["revision"]+1) if v["cand"] else 1; s=v["scope"]["payload"]
        w.admit(K("induction","c",rev),"prediction",c["project"],{"missing_role":r["missing"],"rivals":r["rivals"],"supports":r["supports"],
            "deps":[v["scope"]["key"],v["reading"]["key"],*[o["key"] for o in v["obs"]]],**s,"review":"proposed","evidence_class":"synthetic"},{"provider":"local-induction"})
        print(json.dumps({"candidate":r["missing"],"revision":rev}))

def consume(db,cfg):
    """A fresh process reads everything from storage. The normal lesson path is unmodified."""
    c=J(cfg); src=c["source"]; f=c["fields"]
    with World(db) as w:
        v=view(w); r=conclude(v); cand=v["cand"]; p=cand and cand["payload"]
        live=bool(cand) and set(p["deps"])<=v["active"] and r["missing"]==p["missing_role"] and p["project"]==c["project"] and p["source"]==digest(src) and p["requirement_version"]==c["req"] and sorted(p["roles"])==sorted(f)
        facts={x["key"]:x["payload"] for x in w.project(O,c["project"])["records"] if x["payload"].get("schema")==L.FACT and x["origin"]=="owner-statement"}
        unrelated=any(x["origin"]=="owner-notes" for x in w.project(O)["records"])
    ev,_=event("d3",src,c["reading"],[{f[0]:1,f[1]:"a",f[2]:"x"},{f[0]:1,f[1]:"b",f[2]:"x"},{f[0]:2,f[1]:"a",f[2]:"y"}])
    lesson={"schema":L.SCHEMA,"lineage":"L1","revision":1,"applies":{"profile":PROFILE,"effect":"keep_unseen"},"guard":[["fact","namespace","$f","local_to:$g"],["in","$f","key_fields"],["not_in","$g","key_fields"]],
        "claim":{"include":["$g"]},"check":{"probe":[{"$g":"g1","$f":"v"},{"$g":"g2","$f":"v"}],"expected_kept":[0,1]},"requires":{"primitives":["dedup_first/1"],"profiles":[PROFILE]},"class":"authored_rule","state":"proposed"}
    fd=L.apply(lesson,ev,facts,c["project"])
    m=r["missing"]; rivals=[set(k) for k,pos,_ in d3_lattice([o["payload"] for o in v["obs"]]) if not pos] if m is not None else []
    print(json.dumps({"status":r["status"],"rivals":r["rivals"],"candidate_live":live,"missing_role":m if live else None,"supports":len(r.get("supports",[])),
        "experimental_probe":{"rows_differ_only_in_role":m,"program_keeps":1,"requirement_keeps":2} if live else None,
        "normal_consumer":{"authorized_facts":len(facts),"verdict":fd["verdict"],"reason":fd["reason"],"needs":(fd["needs"] or "").rsplit(":",1)[0] or None,"preview":fd["check"]},
        "namespace_fact_true_in_rivals":[sum(k=={0,m} for k in rivals),len(rivals)] if m is not None else None,"spent":len(v["dec"]),"unrelated_kept":unrelated}))

def withdraw(db,cfg,n):
    with World(db) as w:
        v=view(w); o=next(x for x in v["obs"] if x["payload"]["n"]==int(n)); gone=w.withdraw(O,EXP,f"{EXP}/o{n}",o["revision"])
        # the answered question stays charged and closed: it is never asked again automatically
        d=v["dec"][int(n)]; w.admit(K("planner",f"d{n}",2),"decision",v["scope"]["scope"],dict(d["payload"],closed=True),{"provider":"local-planner"})
        print(json.dumps({"withdrawn":len(gone),"replay":w.admit(K(EXP,f"o{n}"),"observation",v["scope"]["scope"],o["payload"],{"provider":EXP}).outcome}))

def contradict(db,cfg):
    with World(db) as w:
        v=view(w); o=v["obs"][-1]["payload"]
        w.admit(K(EXP,"late"),"observation",v["scope"]["scope"],dict(o,n=9,required_both=not o["required_both"]),{"provider":EXP})
        if conclude(view(w))["status"]=="conflict": w.admit(K("review","conflict"),"objection",v["scope"]["scope"],{"about":v["obs"][-1]["key"]},{"provider":"local"})
        print(json.dumps({"contradicted":True}))

def drop_reading(db,cfg):
    with World(db) as w: print(json.dumps({"withdrawn":len(w.withdraw(O,"reading","reading/r",1))}))

if __name__=="__main__": globals()[sys.argv[1]](*sys.argv[2:])
