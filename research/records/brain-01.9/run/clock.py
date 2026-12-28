"""Time record of Brain 01.9. No cap: the owner lifted every wall-clock limit on 2026-12-28. python -B clock.py LABEL script.py [args]  Appends one start and one stop line per command."""
import sys, json, time, subprocess, os
from pathlib import Path
L = Path(__file__).resolve().parent / "LEDGER.jsonl"
def add(**r):
    with open(L, "a", encoding="utf-8", newline="\n") as h: h.write(json.dumps(r) + "\n")
n = f"{time.time_ns()}-{os.getpid()}"
add(event="start", n=n, what=sys.argv[1], at=time.strftime("%Y-%m-%dT%H:%M:%S"))
t = time.monotonic()
code = subprocess.run([sys.executable, "-B", *sys.argv[2:]], stdin=subprocess.DEVNULL).returncode
s = time.monotonic() - t
add(event="stop", n=n, what=sys.argv[1], seconds=round(s, 1), exit=code)
print(f"[{sys.argv[1]}] exit {code} {s:.1f} s")
sys.exit(0 if code == 0 else 1)
