"""The same timer without a cap, for the work after the owner lifted it. python -B clock_after.py LABEL script.py [args]  Appends to the same ledger."""
import sys, json, time, subprocess
from pathlib import Path
L = Path("<WORK>/brain018/LEDGER.jsonl")
rows = [json.loads(l) for l in L.read_text().splitlines()]
spent, n = sum(r.get("seconds", 0) for r in rows if r["event"] == "stop"), 1 + max(r["n"] for r in rows)
def add(**r):
    with open(L, "a", encoding="utf-8", newline="\n") as h: h.write(json.dumps(r) + "\n")
add(event="start", n=n, what=sys.argv[1], spent_before=round(spent, 1), after_the_cap="lifted by the owner", at=time.strftime("%Y-%m-%dT%H:%M:%S"))
t = time.monotonic()
code = subprocess.run([sys.executable, "-B", *sys.argv[2:]], stdin=subprocess.DEVNULL).returncode
s = time.monotonic() - t
add(event="stop", n=n, what=sys.argv[1], seconds=round(s, 1), exit=code, after_the_cap="lifted by the owner")
print(f"[{sys.argv[1]}] exit {code} {s:.1f} s, total {spent + s:.1f}")
sys.exit(0 if code == 0 else 1)
