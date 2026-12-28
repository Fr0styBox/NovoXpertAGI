from common12 import *
import fg
FILES = ["PLAN-12.md", "run/common12.py", "run/make.py", "run/read12.py", "run/lists12.py", "run/score12.py", "run/freeze.py", "run/items.json", "sealed/labels.json",
         *("kit/" + p.name for p in KIT.iterdir() if p.is_file())]
if (HERE / "FROZEN.json").exists():
    f = load(HERE / "FROZEN.json")
    changed = [n for n, d in f["files"].items() if sha(BASE / n) != d]
    print("changed since the freeze:", changed, "engine same:", fg.commit() == f["engine"])
else:
    save(HERE / "FROZEN.json", dict(files={n: sha(BASE / n) for n in FILES}, engine=fg.commit(), arm_G_code=sha("<WORK>/brain01/run/fg.py"), parent_freeze=sha("<WORK>/brain01/run/F-FROZEN.json"), kit_zip="2041b3f5788ddf204d467b0060c5651c741192980fb7746e7ef23e2d18724b9d"))
    print("frozen", sha(HERE / "FROZEN.json"))
