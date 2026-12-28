from common13 import *
import fg
FILES = ["PLAN-13.md", "rehearse.py", *("run/" + n for n in ("common13.py", "make13.py", "read13.py", "prior13.py", "lists13.py", "act13.py", "score13.py", "freeze.py", "prior.json", "made.json", "items.json")), "sealed/checker.json", "sealed/future.json",
         *("kit/" + p.name for p in sorted((BASE / "kit").iterdir()) if p.is_file())]
if (HERE / "FROZEN.json").exists():
    f = load(HERE / "FROZEN.json")
    print("changed since the freeze:", [n for n, d in f["files"].items() if sha(BASE / n) != d], "engine same:", fg.commit() == f["engine"])
else:
    save(HERE / "FROZEN.json", dict(files={n: sha(BASE / n) for n in FILES}, engine=fg.commit(), reading_code=sha("<WORK>/brain01/run/fg.py"), shared_code=sha("<WORK>/brain012/run/common12.py"), parent_freeze=sha("<WORK>/brain012/run/FROZEN.json"),
         kit_zip="c42b3a090614cd6d7efc504f3a71a08334d4f64929f6dda5614f7c0a6e2a614e"))
    print("frozen", sha(HERE / "FROZEN.json"))
