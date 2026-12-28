"""Evaluate a completed, ordered, sealed local panel after predictions are locked."""
import argparse
import json
from pathlib import Path
from paired_score import score, ARMS, _strict_object


def _links(x):
    if (not isinstance(x, list) or any(type(i) is not str or not i or i.strip() != i for i in x)
            or len(x) != len(set(x))):
        raise ValueError("expected unique, nonblank, canonical directed link IDs")
    return set(x)


def report(ids, records):
    if not isinstance(ids, list) or not (4 <= len(ids) <= 8) or not isinstance(records, list):
        raise ValueError("use the original sealed 4-8 case manifest")
    fields = {"case","gold","C","D","E","links","E_cells","D_cells","E_eligible"}
    answers, links, d_changed, e_changed, eligible = [], [], 0, 0, 0
    for row in records:
        if type(row) is not dict or set(row) != fields:
            raise ValueError("incorrect record fields")
        data = row["links"]
        if type(data) is not dict or set(data) != {"gold", *ARMS}:
            raise ValueError("missing link sets")
        links.append({a: _links(v) for a,v in data.items()})
        cases = {a: row[a] for a in ("case","gold",*ARMS)}
        answers.append(cases)
        for k in ("D_cells","E_cells","E_eligible"):
            if type(row[k]) is not int or row[k] < 0:
                raise ValueError("invalid site count")
        if row["E_cells"] > row["E_eligible"]:
            raise ValueError("excess changes")
        for arm in ("D","E"):
            if not row[arm+"_cells"] and (cases[arm]!=cases["C"] or links[-1][arm]!=links[-1]["C"]):
                raise ValueError("unexplained difference without a geometric change")
        eligible += int(row["E_eligible"]>0)
        d_changed += int(row["D_cells"]>0)
        e_changed += int(row["E_cells"]>0)
    if ids != [r["case"] for r in answers]:
        raise ValueError("panel incomplete or out of order")
    data = score(answers)
    data["exposure_cases"] = dict(E_eligible=eligible,E_changed=e_changed,D_changed=d_changed)
    data["E_exposure_verdict"] = "exposed" if e_changed else "inconclusive_no_exposure"
    for arm in ARMS:
        data["arms"][arm]["exact_link_sets"] = sum(r[arm]==r["gold"] for r in links)
    for key, comp in data["comparisons"].items():
        a,b = key.split("_vs_")
        fixed = [len((r[a]-r[b]) & r["gold"]) for r in links]
        lost = [len((r[b]-r[a]) & r["gold"]) for r in links]
        added = [len((r[a]-r[b])-r["gold"]) for r in links]
        removed = [len((r[b]-r[a])-r["gold"]) for r in links]
        comp["link_changes"] = dict(true_added=sum(fixed),true_lost=sum(lost),
                                    false_added=sum(added),false_removed=sum(removed),
                                    changed_cases=sum(r[a]!=r[b] for r in links))
    ec = data["comparisons"]["E_vs_C"]
    veto = {
        "lost_correct_answer": ec["losses"],
        "new_wrong_accept": ec["new_wrong_accepts"],
        "changed_wrong": ec["changed_wrong_to_wrong"],
        "lost_true_link": ec["link_changes"]["true_lost"],
        "new_false_link": ec["link_changes"]["false_added"],
        "lost_coverage": sum(r["C"] is not None and r["E"] is None for r in answers),
    }
    data["E_panel_veto_counts_vs_C"] = veto
    data["E_panel_quarantine"] = any(veto.values())
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("records", type=Path)
    args = parser.parse_args()
    try:
        def read(p):
            return json.loads(p.read_text(encoding="utf-8-sig"), object_pairs_hook=_strict_object)
        print(json.dumps(report(read(args.manifest), read(args.records)), indent=2, allow_nan=False))
    except (OSError, ValueError) as e:
        parser.error(str(e))
