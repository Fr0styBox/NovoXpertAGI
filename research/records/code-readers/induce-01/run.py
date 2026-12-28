import sys, json, subprocess, uuid, hashlib
from common import *
from induce import Observation, infer
S_=frozenset
def source(names,v):
    fn,seq,store,out,i,row,k=v
    return (f"def {fn}({seq}):\n    {store} = set()\n    {out} = []\n    for {i}, {row} in enumerate({seq}):\n"
            f"        {k} = {row}[\"{names[0]}\"]\n        if {k} not in {store}:\n            {store}.add({k})\n            {out}.append({row})\n    return {out}\n")
VARIANTS={"base":(("number","vendor","branch"),("collect","records","taken","chosen","at","record","tag")),
          "renamed":(("serial","maker","site"),("gather","entries","known","picked","spot","entry","mark"))}
ROWS_SUPPORT=lambda f:[{f[0]:1,f[1]:"a",f[2]:"x"},{f[0]:1,f[1]:"b",f[2]:"x"},{f[0]:2,f[1]:"a",f[2]:"y"}]

def freeze():
    out={}
    for seed in (22201,22202):
        for var,(fields,v) in VARIANTS.items():
            out[f"{seed}-{var}"]=read(seed,"d3",source(fields,v))
    S(W/"readings.json",out)
    (W/"READINGS.sha256").write_text(hashlib.sha256((W/"readings.json").read_bytes()).hexdigest()+"  readings.json\n",newline="\n")

def ask(history,rows):
    return json.loads(subprocess.run([PY,"-I","-B",str(W/"oracle.py")],input=json.dumps({"history":history,"rows":rows}),capture_output=True,text=True,timeout=30,check=True).stdout)

def pair(fields,changed,base):
    a={f:f"{base}{i}" for i,f in enumerate(fields)}
    return [a,{f:(a[f]+"'" if i in changed else a[f]) for i,f in enumerate(fields)}]

def reading_event(raw,var):
    fields,v=VARIANTS[var]; src=source(fields,v)
    ev,info=event("d3",src,raw,ROWS_SUPPORT(fields))
    if not (ev.usable and ev.attrs["effect"]=="keep_unseen" and len(ev.attrs["key_fields"])==1 and ev.attrs["key_fields"][0] in fields):
        return None,info,src,None
    key=ev.attrs["key_fields"][0]; roles=[key]+[f for f in fields if f!=key]
    return ev,info,src,roles

def observe_pair(src,history,roles,changed,base):
    rows=pair(roles,changed,base)
    return {"changed":sorted(changed),"executed_both":len(observe(src,rows)[0])==2,"required_both":ask(history,rows)}

def as_obs(rows): return [Observation(S_(o["changed"]),o["executed_both"],o["required_both"]) for o in rows]

def induce_history(src,history,roles,allowed=None,initial=((),(0,),(1,2))):
    obs=[observe_pair(src,history,roles,set(c),f"q{n}-") for n,c in enumerate(initial)]
    trace=[dict(step="initial",status=(r:=infer(3,S_([0]),as_obs(obs),allowed)).status,survivors=len(r.survivors))]
    asked=0
    while r.status=="ambiguous" and r.question is not None and asked<2:
        o=observe_pair(src,history,roles,set(r.question),f"a{asked}-"); obs.append(o); asked+=1
        r=infer(3,S_([0]),as_obs(obs),allowed)
        trace.append(dict(step="question",changed_roles=o["changed"],answer_keep_both=o["required_both"],executed_keep_both=o["executed_both"],status=r.status,survivors=len(r.survivors)))
    return obs,r,trace

def lesson_of(r):
    """Content comes only from the surviving roles."""
    if r.status!="candidate" or not r.missing and not r.extra: return None
    role=(r.missing or r.extra)[0]
    return {"schema":"private/induced-lesson/0","effect":"keep_unseen","intended_key_roles":sorted(r.intended_key),"missing_roles":list(r.missing),"extra_roles":list(r.extra),
            "guard":{"implementation_key_lacks_roles":list(r.missing)},"probe":{"rows_differ_only_in_roles":list(r.missing),"program_keeps_both":False,"required_keeps_both":True}}

def validate(src,history,roles,lesson):
    """Fresh values, both orders, every non-empty role set. Never fed back into induction."""
    good=total=0
    for mask in range(1,8):
        changed={i for i in range(3) if mask>>i&1}
        for n,rows in enumerate((pair(roles,changed,"v-"),pair(roles,changed,"w-")[::-1])):
            total+=1
            good+=ask(history,rows)==bool(changed&set(lesson["intended_key_roles"])) and (len(observe(src,rows)[0])==2)==bool(changed&{0})
    rows=pair(roles,set(lesson["missing_roles"]),"p-")
    probe=len(observe(src,rows)[0])==1 and ask(history,rows) is True
    return {"cases":total,"correct":good,"probe_exposes_loss":probe,"passed":good==total and probe}

def key_of(i,rev=1): return Key("lab","local-oracle","private/observation/1",f"obs{i}",rev)
def store(path,obs,lesson,ref,extra=True):
    with World(path) as w:
        for i,o in obs: w.admit(key_of(i),"observation","d3",o,{"provider":"local-oracle-simulation"})
        if lesson: w.admit(Key("lab","local-induction","private/induced-lesson/0","lesson",1),"lesson","d3",{"lesson":lesson,"evidence":[i for i,_ in obs],"revocation_ref":ref},{"provider":"local-induction"})
        if extra: w.admit(Key("lab","local-knowledge","private/note/1","unrelated",1),"observation","other",{"note":"unrelated"},{"provider":"owner"})

def rebuild(w):
    """Lesson state is always recomputed from the surviving evidence."""
    recs=w.project("lab")["records"]
    obs=[r["payload"] for r in sorted(recs,key=lambda r:r["key"]) if r["origin"]=="local-oracle"]
    res=infer(3,S_([0]),as_obs(obs))
    stored=[r for r in recs if r["kind"]=="lesson"]
    live=bool(stored) and all(f"obs{i}" in {json.loads(r["key"])[3] for r in recs if r["origin"]=="local-oracle"} for i in stored[0]["payload"]["evidence"])
    return {"status":res.status,"lesson":lesson_of(res),"stored_lesson_active":live,"evidence":len(obs),"unrelated_kept":any(r["origin"]=="local-knowledge" for r in recs)}

def one(seed,history):
    raw=J(W/"readings.json"); out={"seed":seed,"history":history}
    ev,info,src,roles=reading_event(raw[f"{seed}-base"],"base"); out["reading"]=info
    if ev is None: out["blocked"]="reading_incomplete"; return out
    obs,r,trace=induce_history(src,history,roles); lesson=lesson_of(r)
    out.update(trace=trace,result=r.status,lesson=lesson,validation=validate(src,history,roles,lesson) if lesson else None)
    # renamed fields, mapping preserved
    ev2,info2,src2,roles2=reading_event(raw[f"{seed}-renamed"],"renamed")
    if ev2 is None: out["renamed"]={"blocked":info2["admission"]}
    else:
        _,r2,_=induce_history(src2,history,roles2); l2=lesson_of(r2)
        out["renamed"]={"same_meaning":l2==lesson,"validation_passed":bool(l2) and validate(src2,history,roles2,l2)["passed"]}
    # controls
    ctl={}
    r_=infer(3,S_([0]),as_obs(obs[:2])); ctl["failure_evidence_withheld"]=[r_.status,lesson_of(r_) is None]
    bad=obs+[dict(obs[-1],required_both=not obs[-1]["required_both"])]; r_=infer(3,S_([0]),as_obs(bad)); ctl["one_answer_contradicted"]=[r_.status,lesson_of(r_) is None]
    cut=json.loads(json.dumps(raw[f"{seed}-base"])); cut["reading"]["bindings"]=[b for b in cut["reading"]["bindings"] if not b["relation"].startswith("component_")]
    e3,i3,_,_=reading_event(cut,"base"); ctl["required_relation_removed"]=[i3["admission"][0],e3 is None]
    _,r_,t_=induce_history(src,history,roles,allowed=[]); ctl["all_queries_denied"]=[r_.status,lesson_of(r_) is None]
    out["controls"]={k:{"observed":v[0],"no_lesson":v[1]} for k,v in ctl.items()}
    # baselines on the same answers
    singles={i:observe_pair(src,history,roles,{i},f"b{i}-")["required_both"] for i in (1,2)}
    full=[i for i in (1,2) if observe_pair(src,history,roles,{i},f"f{i}-")["required_both"]]
    out["baselines"]={"fixed_template_first_context":{"missing":[1],"correct":lesson is not None and lesson["missing_roles"]==[1],"questions":0},
        "ask_each_context_alone":{"missing":[i for i in singles if singles[i]],"correct":lesson is not None and [i for i in singles if singles[i]]==lesson["missing_roles"],"questions":2},
        "direct_key_comparison_full_requirement":{"missing":full,"correct":lesson is not None and full==lesson["missing_roles"],"questions":0,"note":"given the whole requirement"}}
    # persistence
    d=W/f"store/{seed}-{history}"; d.mkdir(parents=True)
    store(d/"w.sqlite",list(enumerate(obs)),lesson,uuid.uuid4().hex); S(d/"obs.json",obs)
    return out

def withdraw(d):
    with World(d/"w.sqlite") as w:
        before=rebuild(w); last=before["evidence"]-1
        gone=w.withdraw("lab","local-oracle",f"local-oracle/obs{last}",1); assert len(gone)==1
        S(d/"before.json",before); S(d/"after.json",rebuild(w))

def restart(d):
    obs=J(d/"obs.json")
    with World(d/"w.sqlite") as w: persisted=rebuild(w)
    clean_path=d/"clean.sqlite"; store(clean_path,list(enumerate(obs[:-1])),None,None)
    with World(clean_path) as w: clean=rebuild(w)
    with World(d/"w.sqlite") as w:
        replay=w.admit(key_of(len(obs)-1),"observation","d3",obs[-1],{"provider":"local-oracle-simulation"}).outcome
        w.admit(key_of(len(obs)-1,2),"observation","d3",obs[-1],{"provider":"local-oracle-simulation"}); again=rebuild(w)
    S(d/"restart.json",{"after_restart":persisted,"matches_clean_rebuild":persisted==clean,"old_revision_replay":replay,"reintroduced_revision_2":again})

if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd=="freeze": freeze()
    else:
        dirs=[W/f"store/{s}-{h}" for s in (22201,22202) for h in ("H1","H2")]
        if cmd=="runs": S(W/"runs.json",[one(s,h) for s in (22201,22202) for h in ("H1","H2")])
        else:
            for d in dirs: (withdraw if cmd=="withdraw" else restart)(d)
