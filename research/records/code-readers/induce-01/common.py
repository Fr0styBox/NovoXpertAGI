import sys, json, subprocess, hashlib
from dataclasses import asdict
from pathlib import Path
W=Path(__file__).parent; sys.path[:0]=[str(W),str(W/"product")]
from adapters.readers.keyed_filter import syntax_checker
from core.orchestration.profile import PROFILE, admit, support, dedup
from core.orchestration.reader import ErgtReader, Region, Reading, Binding, ReadResult
from core.orchestration import lesson as L, exchange
from core.orchestration.world import World, Key, canonical, digest
import policy
PY=r"<PYTHON>"
SCOPE="keyed-filter/lessons"; SCHEMA="private/lesson-transfer/1"
J=lambda p:json.loads(Path(p).read_text(encoding="utf-8"))
def S(p,o): Path(p).write_text(json.dumps(o,indent=1),encoding="utf-8")

class LessonPolicy(exchange.Policy):
    """Private adapter: same trust configuration, payload is one validated lesson/2 object."""
    def valid(self,record):
        if type(record) is not dict or not exchange.BASE<=set(record) or record["schema"] not in self.schemas or type(record["revision"]) is not int: return None
        p=self.get(record["publisher"],record["scope"])
        if p is None or record["lineage"] not in p.lineages: return None
        if record["kind"]=="withdrawal": return p if set(record)==exchange.BASE else None
        if record["kind"]!="lesson" or set(record)!=exchange.BASE|{"evidence","lesson"}: return None
        if not isinstance(record["evidence"],str) or not record["evidence"].startswith("sha256:") or len(record["evidence"])!=71: return None
        if len(canonical(record))>2048: return None
        try: L.validate(record["lesson"])
        except ValueError: return None
        return p
def trust():
    return LessonPolicy([exchange.ScopePolicy("lab-a",SCOPE,frozenset({"L-transfer","L-unrelated"}),())],destinations={"lab-b"},schemas=frozenset({SCHEMA}))

def read(seed,name,source):
    home=W/f"worker/home-{seed}-J"; cfg=J(home/"worker.json")
    cfg.update(bridge=str(W/"worker"),kit=str(W/"kit"),head=str(W/f"heads/joint-{seed}.npz")); S(home/"worker.json",cfg)
    r=ErgtReader(home=str(home),python=PY,timeout=120).read(Region(name,source,PROFILE))
    return asdict(r)

def revive(d):
    d=dict(d); q=d.pop("reading")
    B=lambda b:Binding(b["head"],b["tail"],b["relation"],tuple(b["span"]),b["score"])
    return ReadResult(**d,reading=None if q is None else Reading(q["source"],tuple(map(B,q["bindings"])),(),tuple(q["unresolved"])))

def observe(source,rows):
    """Isolated execution of a trusted local fixture: kept row indices and state-update count."""
    code=("import sys,json\n"+f"SRC={source!r}\n"+"rows=json.loads(sys.stdin.read());g={};exec(compile(SRC,'fx','exec'),g)\n"
      "line=next(i for i,l in enumerate(SRC.splitlines(),1) if '.add(' in l);hit=[0]\n"
      "def t(f,e,a):\n    if f.f_code.co_filename=='fx' and e=='line' and f.f_lineno==line: hit[0]+=1\n    return t\n"
      "sys.settrace(t);out=next(v for k,v in g.items() if callable(v) and getattr(v,'__code__',None) and v.__code__.co_filename=='fx')(rows);sys.settrace(None)\n"
      "print(json.dumps([[next(i for i,r in enumerate(rows) if r is o) for o in out],hit[0]]))\n")
    return json.loads(subprocess.run([PY,"-I","-B","-c",code],input=json.dumps(rows),capture_output=True,text=True,timeout=30,check=True).stdout)

def event(name,source,raw,rows):
    """Freeze reading, opt-in position check, normal admission, then behaviour support from local tests."""
    region=Region(name,source,PROFILE); res=revive(raw); proof=None
    if res.usable:
        try: proof=policy.prove(source,res.reading)
        except policy.Decline as exc: declined=str(exc)
    used=policy.apply_policy(region,res,proof)
    ev=admit(region,used,"pure",syntax_checker,{"lexer":["tokens","offsets","identifier classes"]})
    kept=observe(source,rows)[0]; twice=[kept,observe(source,rows)[0]]
    checked=support(ev,{"origin":"reviewed-fixture-run","region":ev.region,"state_scope":"call","order":"input","cases":[{"rows":rows,"kept":kept}],"repeat":{"rows":rows,"kept":twice}})
    info=dict(proof_applied=used is not res,admission=[ev.status,ev.reason],after_support=[checked.status,checked.reason],
              usable=checked.usable,effect=ev.attrs.get("effect"),key_field_count=len(ev.attrs.get("key_fields",[])),
              rule_matches_execution=(dedup(ev.attrs,rows)==kept) if ev.attrs.get("effect") else None)
    return checked,info
