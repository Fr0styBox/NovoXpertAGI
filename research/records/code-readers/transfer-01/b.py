import sys
from common import *
from fixtures_b import CASES
UNRELATED={"schema":L.SCHEMA,"lineage":"L-unrelated","revision":1,"applies":{"profile":PROFILE,"effect":"keep_unseen"},
  "guard":[["fact","namespace","$f","local_to:$g"],["not_in","$f","key_fields"],["not_in","$g","key_fields"]],
  "claim":{"include":["$g"]},"check":{"probe":[{"$g":"g1","$f":"v"},{"$g":"g2","$f":"v"}],"expected_kept":[0,1]},
  "requires":{"primitives":["dedup_first/1"],"profiles":[PROFILE]},"class":"authored_rule","state":"proposed"}

def freeze(seed,d):
    d=Path(d); d.mkdir(parents=True)
    S(d/"readings.json",{n:read(seed,"b-"+n,src) for n,(src,_,_) in CASES.items()})

def local_check(rec):
    les=rec["lesson"]; probe=les["check"]["probe"]
    narrow=dedup({"key_fields":["$f"],"uses_position":False,"effect":"keep_unseen"},probe)
    wide=dedup({"key_fields":["$f","$g"],"uses_position":False,"effect":"keep_unseen"},probe)
    return wide==les["check"]["expected_kept"] and narrow!=wide

def open_store(path):
    w=World(path); return w, exchange.Recipient(w,"lab-b",trust())

def active(w):
    return [json.loads(c) for c, in w._db.execute("SELECT current FROM exchange WHERE owner='lab-b' AND active=1 AND current IS NOT NULL ORDER BY lineage")]

def decide(w,name,raw):
    src,facts,rows=CASES[name]; ev,info=event("b-"+name,src,raw,rows)
    findings=[L.apply(r["lesson"],ev,facts,"b-project") for r in active(w)]
    hit=[f for f in findings if f["verdict"]=="predicted_defect"]
    return dict(case=name,**info,selected=[r["lineage"] for r in active(w)],findings=[[f["verdict"],f["reason"]] for f in findings],
                preview=hit[0]["check"] if hit else None,bindings=hit[0]["bindings"] if hit else None,
                predicted_retained=dedup(ev.attrs,rows) if ev.usable else None)

def run(d,outbox):
    d=Path(d); readings=J(d/"readings.json"); out=[]
    for name in CASES:
        for arm in ("B0","B1","B2"):
            path=d/f"{name}-{arm}.sqlite"; w,rcpt=open_store(path)
            with w:
                w.admit(Key("lab-b","local-knowledge","novoxpert.fact/1","project",1),"observation","b-project",CASES[name][1],{"provider":"owner-statement"})
                status=None
                if arm!="B0":
                    rec=json.loads(Path(outbox).read_bytes()) if arm=="B2" else {"schema":SCHEMA,"kind":"lesson","publisher":"lab-a","lineage":"L-unrelated","revision":1,"scope":SCOPE,"evidence":"sha256:"+"0"*64,"lesson":UNRELATED}
                    status=[rcpt.receive(rec,"lab-a"),rcpt.review(local_check)]
                out.append(dict(arm=arm,transfer=status,**decide(w,name,readings[name])))
    S(d/"decisions.json",out)

def dependency(d):
    d=Path(d); raw=J(d/"readings.json")["defect"]
    cut=json.loads(json.dumps(raw)); cut["reading"]["bindings"]=[b for b in cut["reading"]["bindings"] if not b["relation"].startswith("component_")]
    w,_=open_store(d/"defect-B2.sqlite")
    with w: r=decide(w,"defect",cut)
    S(d/"dependency.json",{"removed":"component relation of B's own reading","admission":r["admission"],"preview_present":r["preview"] is not None})

def on_withdraw(d,notice,outbox):
    d=Path(d); readings=J(d/"readings.json"); out={}
    for name in CASES:
        w,rcpt=open_store(d/f"{name}-B2.sqlite")
        with w:
            # an unrelated, quarantined claim and the local knowledge must survive
            rcpt.receive({"schema":SCHEMA,"kind":"lesson","publisher":"lab-a","lineage":"L-unrelated","revision":1,"scope":SCOPE,"evidence":"sha256:"+"0"*64,"lesson":UNRELATED},"lab-a")
            before=len(w.project("lab-b")["records"])
            status=rcpt.receive(json.loads(Path(notice).read_bytes()),"lab-a")
            out[name]=dict(status=status,replay_of_old_lesson=rcpt.receive(json.loads(Path(outbox).read_bytes()),"lab-a"),
                local_records_before_after=[before,len(w.project("lab-b")["records"])],
                unrelated_claim_survives=w._db.execute("SELECT COUNT(*) FROM exchange WHERE lineage='L-unrelated' AND current IS NOT NULL").fetchone()[0]==1)
    S(d/"withdraw.json",out)

def after_restart(d):
    d=Path(d); readings=J(d/"readings.json"); clean={r["case"]:r for r in J(d/"decisions.json") if r["arm"]=="B0"}; out={}
    for name in CASES:
        w,_=open_store(d/f"{name}-B2.sqlite")
        with w: r=decide(w,name,readings[name])
        out[name]=dict(preview_present=r["preview"] is not None,active_claims=len(r["selected"]),
            matches_clean_no_lesson=all(r[k]==clean[name][k] for k in ("admission","usable","findings","preview","predicted_retained","selected")))
    S(d/"restart.json",out)

if __name__=="__main__":
    {"freeze":freeze,"run":run,"dependency":dependency,"withdraw":on_withdraw,"restart":after_restart}[sys.argv[1]](*sys.argv[2:])
