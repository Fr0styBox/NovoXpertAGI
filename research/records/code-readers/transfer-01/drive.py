import subprocess, sys, hashlib
from pathlib import Path
W=Path(__file__).parent; PY=sys.executable
def step(*a): subprocess.run([PY,"-B",*map(str,a)],cwd=W,check=True)
pairs=(("pair1",22201,22202),("pair2",22202,22201))
if sys.argv[1]=="forward":
    for p,a,b in pairs: step("b.py","freeze",b,W/p/"B")
    files=sorted([W/"fixtures_b.py",W/"policy.py",W/"common.py",W/"b.py",W/"score.py",*W.glob("pair*/B/readings.json")])
    (W/"FROZEN.sha256").write_text("".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(W).as_posix()}\n" for f in files))
    for p,a,b in pairs:
        step("a.py","publish",a,W/p/"A"); step("b.py","run",W/p/"B",W/p/"A/outbox.json")
    step("score.py")
else:
    for p,a,b in pairs:
        step("b.py","dependency",W/p/"B"); step("a.py","withdraw",W/p/"A")
        step("b.py","withdraw",W/p/"B",W/p/"A/withdrawal.json",W/p/"A/outbox.json"); step("b.py","restart",W/p/"B")
