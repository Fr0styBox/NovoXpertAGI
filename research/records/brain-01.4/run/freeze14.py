from common14 import *
import fg
FILES = ["PLAN-14.md", *("run/" + p.name for p in sorted(HERE.glob("*.py"))), "run/risk.json", *(k + "/" + p.name for k in ("kit", "kit4") for p in sorted((BASE / k).iterdir()) if p.is_file())]
if (HERE / "FROZEN.json").exists():
    f = load(HERE / "FROZEN.json")
    print("changed since the freeze:", [n for n, d in f["files"].items() if sha(BASE / n) != d], "engine same:", fg.commit() == f["engine"])
else:
    save(HERE / "FROZEN.json", dict(files={n: sha(BASE / n) for n in FILES}, engine=fg.commit(), reading_code=sha("<WORK>/brain01/run/fg.py"), panel_exists=(HERE / "items.json").exists()))
    print("frozen", sha(HERE / "FROZEN.json"), "panel exists:", (HERE / "items.json").exists())
