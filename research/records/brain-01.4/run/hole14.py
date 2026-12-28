"""After the result: a receipt is copied under another record name, then the original is withdrawn. Does the learned rule survive? On copies only. python -B hole14.py"""
from store14 import *
import shutil


def main():
    jobs, out = load(HERE / "jobs.json"), load(HERE / "outcome.json")
    d = HERE / "world-hole"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    res = []
    for n, j in jobs.items():
        if not out["admit"][n]["rules"] or n.endswith("x"):
            continue
        row = dict(branch=n, rules_before=len(out["admit"][n]["rules"]))
        for mode in ("record", "family"):
            f = d / f"{n}.{mode}.sqlite3"
            shutil.copy(HERE / "world-copy" / (n + ".sqlite3"), f)       # receipts live, learned rules taken back
            u, a = j["receipts"][-1]
            row["rules_from_receipts"] = len(admit(f, j)["rules"])
            with World(f) as w:
                row["copy_stored"] = deliver(w, u, a, 9, alias="copy-of-" + u)
                gone = [r for r in live(w)[0] if r["payload"]["root"] == "family-" + u] if mode == "family" else [r for r in live(w)[0] if r["key"] == Key(OWNER, CHECKER, RECEIPT, u, 1).text]
                for r in gone:
                    o = key_of(w, r["key"])
                    w.withdraw(OWNER, CHECKER, CHECKER + "/" + o[3], r["revision"])
            row["rules_after_withdrawal_by_" + mode] = len(admit(f, j)["rules"])
        res.append(row)
    save(HERE / "hole.json", res)
    print(len(res), {k: sum(r[k] for r in res) for k in res[0] if k.startswith("rules")}, {r["copy_stored"] for r in res})


if __name__ == "__main__":
    with ledger("after the result: copied receipt, withdrawn original"):
        main()
