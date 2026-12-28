"""The decision of the plan with the disk results joined in. python -B final18.py [folder sealed]"""
from common18 import *
from metrics18 import Panel
from collections import Counter


def main(folder=HERE, sealed=BASE / "sealed"):
    folder, sealed = Path(folder), Path(sealed)
    P, out, M, S = Panel(folder, sealed), load(folder / "outcome.json"), load(folder / "metrics.json"), load(folder / "store-checks.json")
    gains = []
    for r in rows(folder / "runs.jsonl"):
        if r["route"] != "strict" or r["first"] != "rank" or r["second"] is not None or r["grade"] != "mixed":
            continue
        n, t = r["episode"], P.truth[r["episode"]]
        fixed = [j for j, v in r["arms"]["R"]["candidate"].items() if t[int(j)] == v != r["arms"]["U"]["lesson"].get(j, v)]
        if fixed:
            name = lambda a: f"{n}.{r['snapshot']}.{a}"
            on, off, v = (out[w]["jobs"][name(a)]["experimental"]["D"] for w, a in (("ask", "R"), ("ask_withdrawn", "R"), ("ask", "V")))
            gains += [dict(episode=n, twin=r["twin"], snapshot=r["snapshot"], repaired=fixed, case=c, gone_after_withdrawal=off[c] != P.gold[c]) for c in on if P.gold[c] is not None and on[c] == P.gold[c] != v[c]]
    g, d = S["guard"], dict(M["decision"])
    store = not any(S["different"].values()) and not S["unmatched_workers"] and S["rebuild_same"][0] == S["rebuild_same"][1] and not S["second_gate_pass_writes"]
    guard = g["probes_refused"][0] == g["probes_refused"][1] and not g["attempts_while_answering"] and not g["refused_during_import"] and not g["full_table_present"]
    d.update(changed_rule_gains_on_disk=dict(records=len(gains), distinct_cases=len({x["case"] for x in gains}), gone_after_withdrawal=sum(x["gone_after_withdrawal"] for x in gains)), store_checks=store, guard_checks=guard, checker_harm_unresolved=M["checker harm unresolved"])
    ok = d["rule_without_disk"] and store and guard and d["changed_rule_gains_on_disk"]["gone_after_withdrawal"] > 0
    d["reading"] = "inconclusive" if len(d["informative_pairs"]) < 3 else "met, local" if ok else "not met"
    save(folder / "decision.json", dict(d, gains=gains))
    print(json.dumps(d, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
