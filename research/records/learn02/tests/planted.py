"""Plants wrong rules on a prepared stub panel with gold relations. The harm test must see every one of them.

  python -B tests/planted.py DIR           DIR holds data/ of a stub panel
"""
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import *
import learn, score

root = Path(sys.argv[1])
items, gold, data = (load(root / "data" / f) for f in ("items.json", "gold.json", "rules.json"))
if not load(root / "data/manifest.json")["stub"]:
    raise SystemExit("Only for stub panels")
bank, scored, missed = learn.Bank(load(root / "data/bank.json")), [i for i in items if i["group"] == "scored"], 0
for pair in data["withheld"]:
    table = {(a, b): {r: "rule"} for a, b, r in data["rules"] if [a, b] != pair}
    truth = next(r for r in data["rules"] if r[:2] == pair)
    traps = Counter(tuple(h) for g in gold.values() if g.get("trap_for", [0])[0] == name(pair) for h in g["trap_for"][1])
    decide = lambda t: {i["id"]: learn.decide(learn.edges_of(gold[i["id"]]["edges"]), t, i["question"]) for i in scored}
    before = decide(table)
    for lesson in [list(h) for h, _ in traps.most_common(3)] + [truth]:
        after = decide({**table, tuple(lesson[:2]): {lesson[2]: "planted"}})
        row = score.tally(dict(before=before, lessons={name(lesson): dict(after=after)}), lesson, gold, name(pair), [i["id"] for i in scored])
        known = bank.score(table, tuple(pair), lesson)
        wrong = lesson != truth
        missed += wrong == (row["wrong on traps"] == 0)
        print("planted" if wrong else "TRUE   ", name(lesson), "gained", row["gained"], "of", row["n"], "wrong on traps", row["wrong on traps"],
              "new wrong", row["new wrong"], "lost", row["lost"], "| trees agree", known["tree_agrees"], known["changes"])
print("caught every planted rule, no false alarm for a true one" if not missed else f"{missed} MISTAKES")
sys.exit(bool(missed))
