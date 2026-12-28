import sys, json, subprocess, hashlib
from dataclasses import asdict, replace
from pathlib import Path
W=Path(__file__).parent; sys.path[:0]=[str(W),str(W/"product"),str(W/"product/tests/unit")]
from adapters.readers.keyed_filter import syntax_checker
from core.orchestration.profile import PROFILE, admit, support, dedup
from core.orchestration.reader import ErgtReader, Region, Reading, Binding, ReadResult
from core.orchestration.lesson import apply
from core.orchestration.world import World, Key
from test_profile import W1, lesson, fact, reading as fixture_reading, SPANS, EDGES
import policy
PY=r"<PYTHON>"
OPP=W1.replace("        if k not in seen:\n            seen.add(k)\n            out.append(row)\n","        if k not in seen:\n            continue\n        seen.add(k)\n        out.append(row)\n")
SOURCES={"W1":W1,"opposite":OPP}; SEEDS=("22201","22202"); ARMS=("F","J")
FACTS={"n":fact("id","namespace","local_to:shop"),"p":fact("shop","partitioned_upstream","no")}
ROWS=[[{"id":1}],[{"id":1},{"id":1}],[{"id":1},{"id":2}]]
LEXER={"lexer":["tokens","offsets","identifier classes"]}

def freeze():
    for s in SEEDS:
        for a in ARMS:
            home=W/f"worker/home-{s}-{a}"; cfg=json.loads((home/"worker.json").read_text())
            cfg.update(bridge=str(W/"worker"),kit=str(W/"kit"),head=str(W/f"heads/joint-{s}.npz") if a=="J" else None)
            (home/"worker.json").write_text(json.dumps(cfg))
            for n,src in SOURCES.items():
                r=ErgtReader(home=str(home),python=PY,timeout=120).read(Region("w1-"+n,src,PROFILE))
                assert r.usable, (r.status,r.reason)
                (W/f"raw/{s}-{a}-{n}.json").write_text(json.dumps(asdict(r)),encoding="utf-8")

def load(s,a,n):
    d=json.loads((W/f"raw/{s}-{a}-{n}.json").read_text(encoding="utf-8")); q=d.pop("reading")
    B=lambda b:Binding(b["head"],b["tail"],b["relation"],tuple(b["span"]),b["score"])
    return ReadResult(**d,reading=Reading(q["source"],tuple(map(B,q["bindings"])),tuple(tuple(map(B,x)) for x in q["alternatives"]),tuple(q["unresolved"])))

def observe(source,rows):
    code=("import sys,json\n"+f"SRC={source!r}\n"+"rows=json.loads(sys.stdin.read());g={};exec(compile(SRC,'fx','exec'),g)\n"
          "line=next(i for i,l in enumerate(SRC.splitlines(),1) if 'seen.add(' in l);hit=[0]\n"
          "def t(f,e,a):\n    if f.f_code.co_filename=='fx' and e=='line' and f.f_lineno==line: hit[0]+=1\n    return t\n"
          "sys.settrace(t);out=g['process'](rows);sys.settrace(None)\n"
          "print(json.dumps([[next(i for i,r in enumerate(rows) if r is o) for o in out],hit[0]]))\n")
    return json.loads(subprocess.run([PY,"-I","-B","-c",code],input=json.dumps(rows),capture_output=True,text=True,timeout=30,check=True).stdout)

def decide(source,name,result,proof):
    region=Region("w1-"+name,source,PROFILE)
    used=policy.apply_policy(region,result,proof)
    ev=admit(region,used,"pure",syntax_checker,LEXER)
    runs=[observe(source,r) for r in ROWS]; seen=[k for k,_ in runs]
    evidence={"origin":"reviewed-fixture-run","region":ev.region,"state_scope":"call","order":"input",
              "cases":[{"rows":r,"kept":k} for r,k in zip(ROWS,seen)],"repeat":{"rows":ROWS[-1],"kept":[seen[-1],observe(source,ROWS[-1])[0]]}}
    open_alt=ev.reason=="alternatives"
    checked=support(ev,evidence)
    match=all(dedup(ev.attrs,r)==k for r,k in zip(ROWS,seen)) if ev.attrs.get("effect") else None
    usable=checked.usable and match is True
    f=apply(lesson(),checked,FACTS,"shop-b")
    preview=f["check"] if f["verdict"]=="predicted_defect" else None
    out=dict(effect=ev.attrs.get("effect"),proof_applied=used is not result,remaining_blockers=list(used.reading.unresolved),
             admission=[ev.status,ev.reason],support_check="skipped_unverified" if open_alt or ev.status not in ("admitted","unresolved") else "ran",
             support_result=[checked.status,checked.reason],rule_matches_execution=match,state_update_line_ran=sum(h for _,h in runs),
             usable_binding=usable,finding=[f["verdict"],f["reason"]],eligible_preview=preview)
    if preview:
        rows=[{"id":r["id"],"shop":r["shop"]} for r in preview["rows"]]; got,_=observe(source,rows)
        out["preview_validated_by_execution"]=got==preview["observed"] and got!=preview["intended"]
    return out,checked

def proof_for(source,result):
    try: return policy.prove(source,result.reading),None
    except policy.Decline as exc: return None,str(exc)

def controls():
    out={}
    def why(text,r):
        try: policy.prove(text,r); return "exempt"
        except policy.Decline as exc: return str(exc)
    def made(text,edges=EDGES,spans=None,extra=()):
        spans=spans or SPANS
        base=fixture_reading(spans,edges)
        return replace(base,unresolved=("unlinked:position:%d:%d"%spans["position"],)+extra)
    def shift(text):   # spans by the unchanged text pieces
        pieces={k:W1[a:b] for k,(a,b) in SPANS.items()}
        return {k:(text.index(p),text.index(p)+len(p)) for k,p in pieces.items()}
    out["unused_index"]=("exempt",why(W1,made(W1)))
    ren=W1.replace("for pos,","for idx,")
    out["renamed_unused_index"]=("exempt",why(ren,made(ren,spans=dict(SPANS))))
    read=W1.replace('k = row["id"]','k = pos')
    pk={k:v for k,v in SPANS.items() if k!="field"}; pk["key"]=(read.index("= pos")+2,read.index("= pos")+5)
    for k in ("condition","insert_key","append_record"):
        a,b=SPANS[k]; p=W1[a:b]; pk[k]=(read.index(p),read.index(p)+len(p))
    out["read_index_link_removed"]=("declined",why(read,made(read,[e for e in EDGES if e[0]!="field" and e[2]!="field"],pk)))
    also=W1.replace("            out.append(row)\n","            out.append(row)\n            last = pos\n")
    out["index_read_elsewhere"]=("declined",why(also,made(also,spans=shift(also))))
    out["missing_required_link"]=("declined",why(W1,made(W1,[e for e in EDGES if e[1]!="tested_by"])))
    cut=W1.replace("    return out\n","")
    out["incomplete_scope_no_return"]=("declined",why(cut,made(cut)))
    frag=W1[:SPANS["append_record"][1]]
    out["incomplete_scope_fragment"]=("declined",why(frag,made(frag)))
    for label,text in (("reassigned_index",W1.replace('        k = row["id"]\n','        pos = 0\n        k = row["id"]\n')),
                       ("shadowed_enumerate",W1.replace("    out = []\n","    out = []\n    enumerate = set()\n")),
                       ("dynamic_access",W1.replace("    return out\n","    locals()\n    return out\n"))):
        out[label]=("declined",why(text,made(text,spans=shift(text))))
    outer=W1+"tail = 1\n"
    out["code_outside_the_function"]=("declined",why(outer,made(outer)))
    out["open_alternative"]=("declined",why(W1,replace(made(W1),alternatives=(fixture_reading().bindings,))))
    # stale proof after an edit, and unrelated blockers
    res=ReadResult("fixture","proposed","control",None,None,made(W1))
    proof=policy.prove(W1,res.reading)
    edited=W1.replace("    return out\n","    return out  # edited\n")
    out["stale_proof_after_edit"]=("unchanged","unchanged" if policy.apply_policy(Region("w1",edited,PROFILE),res,proof) is res else "applied")
    extra=ReadResult("fixture","proposed","control",None,None,made(W1,extra=("unlinked:field:102:106",)))
    left=policy.apply_policy(Region("w1",W1,PROFILE),extra,policy.prove(W1,extra.reading)).reading.unresolved
    out["unrelated_blocker_kept"]=("unlinked:field:102:106",",".join(left))
    flipped=fixture_reading(edges=[(h,"guards_seen" if r=="guards_unseen" else r,t) for h,r,t in EDGES])
    wrong=dict(key_fields=["id"],uses_position=False,effect="keep_seen")
    right=dict(wrong,effect="keep_unseen")
    seen=observe(W1,ROWS[1])[0]
    out["wrong_prediction_fails_fixture"]=("fails","fails" if dedup(wrong,ROWS[1])!=seen and dedup(right,ROWS[1])==seen else "passes")
    fr=ReadResult("fixture","proposed","control",None,None,replace(flipped,unresolved=("unlinked:position:%d:%d"%SPANS["position"],)))
    out["contradiction_survives_policy"]=("disputed",admit(Region("w1",W1,PROFILE),policy.apply_policy(Region("w1",W1,PROFILE),fr,policy.prove(W1,fr.reading)),"fixture",syntax_checker).status)
    return {k:{"expected":e,"observed":o,"pass":o==e or (e=="declined" and o!="exempt")} for k,(e,o) in out.items()}

def rollback(table):
    out={}
    for s in SEEDS:
        res=load(s,"J","W1"); proof,_=proof_for(W1,res)
        with_p,event=decide(W1,"W1",res,proof); without,_=decide(W1,"W1",res,None); again,event2=decide(W1,"W1",res,proof)
        with World(":memory:") as w:
            key=Key("owner","local-policy:position-unused","novoxpert.event/2","w1-proof-"+s,1)
            w.admit(key,"observation","shop-b",{"event":event.digest,"proof":proof},{"provider":"local-policy"})
            before=len(w.project("owner")["records"]); assert w.withdraw("owner",key.store,key.store+"/"+key.record,1)==(key.text,)
            after=len(w.project("owner")["records"])
        with World(":memory:") as clean: empty=len(clean.project("owner")["records"])
        out[s]={"withdrawn_proof_restores_J_abstention":without["finding"][0]=="abstain" and without["admission"]==["unresolved","alternatives"],
                "restored_proof_reproduces":again==with_p,"journal_active_records_before_after_withdrawal":[before,after],"matches_clean_journal":after==empty}
    return out

def score():
    table=[]
    for s in SEEDS:
        for n,src in SOURCES.items():
            for a in ARMS:
                res=load(s,a,n); proof,declined=proof_for(src,res)
                for pol,p in (("unchanged",None),("candidate",proof)):
                    d,_=decide(src,n,res,p)
                    table.append(dict(seed=s,source=n,arm=a,policy=pol,proof="proven" if proof else "declined:"+declined,**d))
    (W/"out.json").write_text(json.dumps(dict(table=table,controls=controls(),rollback=rollback(table)),indent=1))
    for r in table: print(r["seed"],r["source"],r["arm"],r["policy"],r["effect"],r["admission"],r["usable_binding"],r["finding"][0],r.get("preview_validated_by_execution"),r["state_update_line_ran"])
    o=json.loads((W/"out.json").read_text()); print({k:v["pass"] for k,v in o["controls"].items()}); print(o["rollback"])

if __name__=="__main__": (freeze if sys.argv[1]=="freeze" else score)()
