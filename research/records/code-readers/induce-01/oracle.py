"""Independent requirement oracle (synthetic teacher simulation). Run as its own process; nothing imports it."""
import sys, json
IDENTITY={"H1":[{"number","vendor"},{"serial","maker"}],"H2":[{"number","branch"},{"serial","site"}]}
q=json.loads(sys.stdin.read()); a,b=q["rows"]
fields=next(s for s in IDENTITY[q["history"]] if s<=set(a))
print(json.dumps(any(a[f]!=b[f] for f in fields)))
