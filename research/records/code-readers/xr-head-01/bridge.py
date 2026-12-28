"""One W1 bridge through the normal ErgtReader adapter, with an opposite-branch negative. Product files are only read."""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path
J=Path(__file__).parent; P=Path(r"<WORK>\review01"); X=P/"xr"
sys.path[:0]=[str(P/"product"),str(P/"product/tests/unit")]
from adapters.readers.keyed_filter import syntax_checker
from core.orchestration.profile import PROFILE, admit, support, dedup
from core.orchestration.reader import ErgtReader, Region
from core.orchestration.lesson import apply
from test_profile import W1, lesson, fact
PY=r"<PYTHON>"
OPP=W1.replace("        if k not in seen:\n            seen.add(k)\n            out.append(row)\n","        if k not in seen:\n            continue\n        seen.add(k)\n        out.append(row)\n")
assert OPP!=W1
# declared, hand-typed recipient facts; unchanged between the two readers
FACTS={"n":fact("id","namespace","local_to:shop"),"p":fact("shop","partitioned_upstream","no")}
def tree(): return hashlib.sha256(b"".join(p.read_bytes() for p in sorted((P/"product").rglob("*.py")))).hexdigest()
def observe(source, rows):
    """Run our own public example in a separate isolated process: behaviour independent of the reader."""
    code=source+"import json,sys\nrows=json.loads(sys.stdin.read())\nout=process(rows)\nprint(json.dumps([next(i for i,r in enumerate(rows) if r is o) for o in out]))\n"
    return json.loads(subprocess.run([PY,"-I","-B","-c",code],input=json.dumps(rows),capture_output=True,text=True,timeout=30,check=True).stdout)
def make(seed, head):
    home=J/f"worker/home-{seed}-{'J' if head else 'F'}"; home.mkdir(exist_ok=True)
    text=(P/"worker/ergt_reader.py").read_text(encoding="utf-8")
    old="with torch.no_grad():\n            out = model(cr.collate([example]))\n        pred, _ = cr.decode(out, [example])"
    assert old in text
    text=text.replace(old,"sys.path.insert(0, config['bridge'])\n        import bridge_head\n        pred = bridge_head.predict(model, cr, example, config)")
    (home/"ergt_reader.py").write_text(text,encoding="utf-8")
    ck=X/f"job/runs/fit-diverse-A1-{seed}/reader.pt"
    (home/"worker.json").write_text(json.dumps(dict(checkpoint=str(ck),version=f"ergt-code-xr01/diverse-A1-{seed}"+("+head01J" if head else ""),
        fingerprint="sha256:"+hashlib.sha256(ck.read_bytes()).hexdigest(),reader_code=str(X),bridge=str(J/"worker"),kit=str(J/"kit"),
        head=str(J/f"out/joint-{seed}.npz") if head else None)))
    return ErgtReader(home=str(home),python=PY,timeout=120)
def trace(reader, source, name):
    region=Region(name,source,PROFILE); res=reader.read(region); ev=admit(region,res,"pure",syntax_checker,{"lexer":["tokens","offsets","identifier classes"]})
    rows=[[{"id":1}],[{"id":1},{"id":1}],[{"id":1},{"id":2}]]
    seen=[observe(source,r) for r in rows]
    evidence={"origin":"reviewed-fixture-run","region":ev.region,"state_scope":"call","order":"input","cases":[{"rows":r,"kept":k} for r,k in zip(rows,seen)],
              "repeat":{"rows":rows[-1],"kept":[seen[-1],observe(source,rows[-1])]}}
    checked=support(ev,evidence)
    f=apply(lesson(),checked,FACTS,"shop-b")
    out=dict(provider=res.provider,admit=[ev.status,ev.reason],effect=ev.attrs.get("effect"),key_fields=ev.attrs.get("key_fields"),
             after_behaviour=[checked.status,checked.reason],usable=checked.usable,
             rule_matches_execution=all(dedup(ev.attrs,r)==k for r,k in zip(rows,seen)) if ev.attrs.get("effect") else None,
             left_open=list(res.reading.unresolved) if res.usable else None,
             finding=[f["verdict"],f["reason"]],proposed_check=f["check"])
    if f["check"]:
        rows2=[{"id":r["id"],"shop":r["shop"]} for r in f["check"]["rows"]]
        out["independent_run_of_proposed_check"]=dict(observed_by_execution=observe(source,rows2),predicted_by_finding=f["check"]["observed"],intended=f["check"]["intended"])
    return out
before=tree(); report={}
for seed in (22201,22202):
    original=make(seed,False); joint=make(seed,True); r={}
    for name,src in (("W1",W1),("opposite_branch",OPP)):
        r[name]=dict(original=trace(original,src,"w1-"+name),with_head=trace(joint,src,"w1-"+name))
    again=trace(original,W1,"w1-W1")
    r["rollback_to_original_reproduces"]=again==r["W1"]["original"]
    report[str(seed)]=r
report["product_python_files_unchanged"]=tree()==before
report["notes"]="Facts and lesson are declared, hand-typed fixtures. No journal or external write was made, so journal rollback was not exercised."
(J/"out/bridge.json").write_text(json.dumps(report,indent=1)); print(json.dumps(report,indent=1))
