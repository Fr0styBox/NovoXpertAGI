from common16 import *
import fg, subprocess
F14 = ["<WORK>/brain015/run/" + n for n in ("make15.py", "clash15.py", "FROZEN.json", "scores.jsonl", "metrics.json", "outcome.json", "natural/panel.jsonl", "natural/items.json")] + ["<WORK>/brain015/sealed/natural/gold.json"]
FILES = ["PLAN-16.md", *("run/" + p.name for p in sorted(HERE.glob("*.py"))), "run/risk.json", *("kit/" + p.name for p in sorted((BASE / "kit").iterdir()) if p.is_file())]
head = lambda: subprocess.run(["git", "-C", "<WORK>/brain015/store", "rev-parse", "HEAD"], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()
clean = lambda: not subprocess.run(["git", "-C", "<WORK>/brain015/store", "status", "--porcelain"], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()
if (HERE / "FROZEN.json").exists():
    f = load(HERE / "FROZEN.json")
    print("changed:", [n for n, d in f["files"].items() if sha(BASE / n) != d], "01.5 changed:", [n for n, d in f["earlier"].items() if sha(n) != d], "engine same:", fg.commit() == f["engine"], "store same:", head() == f["store"] and clean())
else:
    save(HERE / "FROZEN.json", dict(files={n: sha(BASE / n) for n in FILES}, earlier={n: sha(n) for n in F14}, engine=fg.commit(), store=head(), store_clean=clean(), reading_code=sha("<WORK>/brain01/run/fg.py"), panel_exists=(HERE / "items.json").exists()))
    print("frozen", sha(HERE / "FROZEN.json"), head(), "panel exists:", (HERE / "items.json").exists())
