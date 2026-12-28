"""One finished T repair through the private graph: reading, one yes/no check, corrected decision, restart, withdrawal. Scratch store only."""
from common12 import *
import run_e
from lists12 import panel


def main():
    logs, S, labels = load(HERE / "asked.json"), {s.id: (s, r) for s, _, r in panel()}, load(SEALED / "labels.json")
    items = {i["id"]: i for i in load(HERE / "items.json")}
    pick = None
    for want in (2, 1):                                     # first T question, in asking order, whose reply alone turns a not correct answer into the right one
        for k in (4, 8):
            for x in logs[f"T/{k}"]:
                s, g = S[x["story"]][0], frozenset(map(tuple, x["group"]))
                if not pick and x["rank"] == want and s.solve(s.C)["answer"] != labels[s.id]["target"] == s.solve(s.apply({g: x["reply"]}))["answer"]:
                    pick = s, g, x
    s, g, x = pick
    row = S[s.id][1]
    lab, k = run_e.Lab(), run_e.key("kinship_text/brain01.2t-scratch")
    item = dict(items[s.id], family="family-" + digest(s.id)[:12], chain=digest([s.id, "chain"])[:16])
    record, trace_ = lab.observe(lab.capture(item), k)
    path = HERE / "demo.sqlite3"
    path.unlink(missing_ok=True)
    asked = next(e for e in sorted(g) if e in s.C)
    rel = [s.names[asked[0]], asked[2], s.names[asked[1]]]
    scope = k["scope"]
    out = {}

    def decide(w):
        """The decision from the reading plus whatever checks are alive in the store."""
        replies = {g: r["payload"]["verdict"] for r in w.project(run_e.OWNER, scope)["records"] if r["state"] != "withdrawn" and "verdict" in r["payload"] and r["payload"].get("episode") == s.id}
        d = s.solve(s.apply(replies))
        return dict(live_checks=len(replies), status=d["status"], state="correct" if d["answer"] == labels[s.id]["target"] else "open" if d["answer"] is None else "wrong", cost=d["cost"])
    with lab.World(path) as w:
        lab.admit(w, k, item, trace_, record)
        out["before"] = decide(w)
        v = lab.check(w, k, s.id, item["family"], [rel], [rel] if x["reply"] else [], by="simulated-checker")[0]
        out["check"] = dict(ok=v["ok"], verdict=v.get("verdict"), relation_state=v.get("state"))
        out["after"] = decide(w)
    with lab.World(path) as w:
        out["after reopening"] = decide(w)
        lab.guard.withdraw_root(w, run_e.OWNER, "family:" + item["family"], "operator", scope=scope)
        out["after withdrawal"] = decide(w)
        again = lab.check(w, k, s.id, item["family"], [rel], [rel] if x["reply"] else [], by="simulated-checker")[0]
        out["check replayed after withdrawal"] = again.get("reason")
        out["rebuild"] = lab.guard.rebuild_verify(w, run_e.OWNER, scope)["status"]
    t = s.trace(s.C)
    e = row["evidence"][row["edges"].index(list(asked))]
    margins = sorted(row["margins"])
    out["trace"] = dict(length=s.k, tier=x["rank"], reply="YES" if x["reply"] else "NO", asked_position=1 + logs[f"T/{s.k}"].index(x), claim=f"person {asked[0]} - {K.LEXICON[asked[2]][0]} - person {asked[1]}", claim_in_minimum_proof=bool(g & t.may),
                        baseline=dict(status=t.outcome["status"], cost=t.outcome["cost"], minimum_proof_edges=len(t.may)), graph_alert=s.claims[s.uid(g)].inverse_alert, text_alert=s.claims[s.uid(g)].no_text_support,
                        reader=dict(slot=e["slot"], score=round(e["score"], 3), score_residual=e["residual"], margin=round(s.claims[s.uid(g)].margin, 3), margin_rank=f"{1 + margins.index(row['margins'][row['edges'].index(list(asked))])} of {len(margins)}",
                                    source_log_probability=round(e["source"][0], 4), target_log_probability=round(e["target"][0], 4)))
    save(HERE / "demo.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    with ledger("one repair through the private graph"):
        main()
