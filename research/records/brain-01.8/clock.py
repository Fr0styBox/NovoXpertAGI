"""Parent timer. python -B clock.py LABEL script.py [args]  Appends start and stop to LEDGER.jsonl; every start, failure and helper counts. Hard cap 1500 s."""
import sys, json, time, subprocess
from pathlib import Path
L, CAP = Path("<WORK>/brain018/LEDGER.jsonl"), 1500
rows = [json.loads(l) for l in L.read_text().splitlines()] if L.exists() else []
spent = sum(r.get("seconds", 0) for r in rows if r["event"] == "stop")
def add(**r):
    with open(L, "a", encoding="utf-8", newline="\n") as h: h.write(json.dumps(r) + "\n")
n = 1 + max([r["n"] for r in rows], default=0)
if spent >= CAP: raise SystemExit(f"cap reached {spent}")
add(event="start", n=n, what=sys.argv[1], spent_before=round(spent, 1), at=time.strftime("%Y-%m-%dT%H:%M:%S"))
t = time.monotonic()
try: code = subprocess.run([sys.executable, "-B", *sys.argv[2:]], stdin=subprocess.DEVNULL, timeout=CAP - spent).returncode
except subprocess.TimeoutExpired: code = "cap"
s = time.monotonic() - t
add(event="stop", n=n, what=sys.argv[1], seconds=round(s, 1), exit=code)
print(f"[{sys.argv[1]}] exit {code} {s:.1f} s, total {spent + s:.1f} of {CAP}")
sys.exit(0 if code == 0 else 1)
