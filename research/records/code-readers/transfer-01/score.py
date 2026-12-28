"""Separate scorer. Holds the evaluation answers; A and B never import it."""
from common import *
from fixtures_b import CASES
IDENTITY={"defect":["tenant","ticket"],"correct":["region","serial"],"intent":["ticket"]}
def intended(rows,fields):
    seen,out=set(),[]
    for i,r in enumerate(rows):
        k=tuple(r[f] for f in fields)
        if k not in seen: seen.add(k); out.append(i)
    return out
res={}
for p in ("pair1","pair2"):
    rows=J(W/p/"B/decisions.json"); table=[]
    for r in rows:
        src,_,data=CASES[r["case"]]; kept,updates=observe(src,data); want=intended(data,IDENTITY[r["case"]])
        verified=False; probe=None
        if r["preview"]:
            pr=r["preview"]["rows"]; got=observe(src,pr)[0]
            probe=dict(execution_equals_predicted=got==r["preview"]["observed"],requirement_equals_intended=intended(pr,IDENTITY[r["case"]])==r["preview"]["intended"],exposes_loss=got!=intended(pr,IDENTITY[r["case"]]))
            verified=all(probe.values())
        table.append(dict(case=r["case"],arm=r["arm"],transfer=r["transfer"],admission=r["admission"],after_support=r["after_support"],proof_applied=r["proof_applied"],usable=r["usable"],
            selected=r["selected"],findings=r["findings"],preview=r["preview"] is not None,preview_check=probe,verified_useful_check=verified,
            predicted_retained=r["predicted_retained"],executed_retained=kept,intended_retained=want,prediction_matches_execution=r["predicted_retained"]==kept if r["predicted_retained"] is not None else "unverified",
            program_meets_requirement=kept==want,state_updates=updates,duplicate_path_taken=len(data)-len(kept)))
    by={(t["case"],t["arm"]):t for t in table}
    res[p]=dict(table=table,gain_on_defect=by["defect","B2"]["verified_useful_check"] and not by["defect","B0"]["verified_useful_check"] and not by["defect","B1"]["verified_useful_check"],
        false_previews=sum(t["preview"] for t in table if t["case"]!="defect"),
        negative_transfer=any(by[c,a]["usable"]!=by[c,"B0"]["usable"] or by[c,a]["predicted_retained"]!=by[c,"B0"]["predicted_retained"] for c in CASES for a in ("B1","B2")),
        a=J(W/p/"A/a.json"))
S(W/"score.json",res)
for p,v in res.items():
    print(p,"gain",v["gain_on_defect"],"false",v["false_previews"],"neg",v["negative_transfer"],v["a"]["derivation"],v["a"]["withheld_evidence_result"],v["a"].get("privacy"))
    for t in v["table"]: print(" ",t["case"],t["arm"],t["transfer"],t["admission"],t["usable"],t["findings"],t["verified_useful_check"],t["prediction_matches_execution"])
