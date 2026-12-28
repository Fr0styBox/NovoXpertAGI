import sys, hashlib
from common import *
# A's private inputs
W1='''def process(rows):
    seen = set()
    out = []
    for pos, row in enumerate(rows):
        k = row["id"]
        if k not in seen:
            seen.add(k)
            out.append(row)
    return out
'''
A_ROWS=[{"shop":"s1","id":1},{"shop":"s2","id":1},{"shop":"s1","id":1}]
CONTRACT={"identity":["shop","id"]}   # declared by A's owner

def derive(ev,contract,rows,execution):
    """Template instantiation: the guard shape is the fixed lesson/2 form; variables come from the observed difference."""
    if not ev.usable or execution is None: return None,"no_verified_failure"
    have=ev.attrs["key_fields"]; missing=[f for f in contract["identity"] if f not in have]
    if len(missing)!=1 or len(have)!=1 or ev.attrs["effect"]!="keep_unseen": return None,"difference_outside_template"
    intended=dedup(dict(ev.attrs,key_fields=contract["identity"]),rows)
    if execution==intended or dedup(ev.attrs,rows)!=execution: return None,"no_disagreement"
    return {"schema":L.SCHEMA,"lineage":"L-transfer","revision":1,"applies":{"profile":PROFILE,"effect":"keep_unseen"},
      "guard":[["fact","namespace","$f","local_to:$g"],["in","$f","key_fields"],["not_in","$g","key_fields"]],
      "claim":{"include":["$g"]},"check":{"probe":[{"$g":"g1","$f":"v"},{"$g":"g2","$f":"v"}],"expected_kept":[0,1]},
      "requires":{"primitives":["dedup_first/1"],"profiles":[PROFILE]},"class":"authored_rule","state":"proposed"},"derived"

def publish(seed,d):
    d=Path(d); d.mkdir(parents=True)
    raw=read(seed,"a-w1",W1); S(d/"reading.json",raw)
    ev,info=event("a-w1",W1,raw,A_ROWS)
    execution=observe(W1,A_ROWS)[0]
    lesson,why=derive(ev,CONTRACT,A_ROWS,execution)
    withheld=derive(ev,CONTRACT,A_ROWS,None)
    out=dict(event=info,disagreement=execution!=dedup(dict(ev.attrs,key_fields=CONTRACT["identity"]),A_ROWS),derivation=why,
             withheld_evidence_result=withheld[1],lesson_issued_when_withheld=withheld[0] is not None)
    if lesson:
        evidence={"reading":digest(raw),"execution":execution,"contract":CONTRACT}
        with World(d/"a.sqlite") as w:
            w.admit(Key("lab-a","local-evidence","private/failure/1","w1",1),"observation",SCOPE,evidence,{"provider":"local-execution"})
        rec={"schema":SCHEMA,"kind":"lesson","publisher":"lab-a","lineage":"L-transfer","revision":1,"scope":SCOPE,"evidence":"sha256:"+digest(evidence).split(":")[-1],"lesson":lesson}
        sent=exchange.prepare(rec,"lab-b",exchange.approval_for(rec,"lab-b"),trust())
        assert sent is not None
        payload=exchange.preview(sent); (d/"outbox.json").write_bytes(payload)
        def values(o):
            if isinstance(o,dict): return [x for k,v in o.items() for x in [k,*values(v)]]
            return [x for v in o for x in values(v)] if isinstance(o,list) else [o]
        private={"id","shop","s1","s2","seen","out","rows","row","pos","k","process"}
        out["privacy"]=dict(payload_bytes=len(payload),private_tokens_in_payload=sorted(private&{v for v in values(sent) if isinstance(v,str)}),
            source_lines_in_payload=sum(l.strip() in payload.decode() for l in W1.splitlines() if len(l.strip())>6))
    S(d/"a.json",out)

def withdraw(d):
    d=Path(d)
    with World(d/"a.sqlite") as w:
        gone=w.withdraw("lab-a","local-evidence","local-evidence/w1",1); left=len(w.project("lab-a")["records"])
    rec={"schema":SCHEMA,"kind":"withdrawal","publisher":"lab-a","lineage":"L-transfer","revision":1,"scope":SCOPE}
    sent=exchange.prepare(rec,"lab-b",exchange.approval_for(rec,"lab-b"),trust()); assert sent
    (d/"withdrawal.json").write_bytes(exchange.preview(sent)); S(d/"a-withdraw.json",{"records_deactivated":len(gone),"active_records_left":left})

if __name__=="__main__":
    publish(sys.argv[2],sys.argv[3]) if sys.argv[1]=="publish" else withdraw(sys.argv[2])
