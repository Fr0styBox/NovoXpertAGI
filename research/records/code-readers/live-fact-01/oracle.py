"""Synthetic requirement oracle, own process. Logs each request id for accounting only."""
import sys, json
from pathlib import Path
q=json.loads(sys.stdin.read()); d=json.loads(Path(sys.argv[1]).read_text())
with open(sys.argv[1]+".log","a") as f: f.write(q["id"]+"\n")
a,b=q["rows"]; print(json.dumps(any(a[f]!=b[f] for f in d["identity"])))
