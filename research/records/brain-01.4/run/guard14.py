"""After the result, exploratory: a new rule may open a question but not replace an answer; the replacement is reported instead. python -B guard14.py"""
from common14 import *
from collections import Counter


def main():
    out, stay = {}, Counter()
    for l in open(HERE / "scores.jsonl"):
        r = json.loads(l)
        if r["condition"] not in ("warm-clean", "cold-clean", "warm-corrupt", "cold-corrupt", "warm-clean/gate U"):
            continue
        for name, after in (("as run", r["after"]), ("no overwriting", r["before"] if r["before"] is not None else r["after"]), ("changed answer withheld", r["after"] if r["before"] in (None, r["after"]) else None)):
            c = out.setdefault(r["condition"], {}).setdefault(r["arm"], {}).setdefault(name, Counter())
            y = r["reference"]
            c["net"] += (after == y) - (r["before"] == y) if y else 0
            c["new_wrong"] += after is not None and after != y and (r["before"] is None or r["before"] == y)
            c["answers_changed"] += r["before"] is not None and r["after"] != r["before"]
    save(HERE / "guard-extra.json", out)
    for c, v in out.items():
        print(c, {a: {k: (x["net"], x["new_wrong"], x["answers_changed"]) for k, x in w.items()} for a, w in v.items() if a in ("trace", "split", "q0", "q1", "q2", "q3")})


if __name__ == "__main__":
    with ledger("exploratory: no overwriting"):
        main()
