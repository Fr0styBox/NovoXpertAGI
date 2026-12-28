"""Audit the exported Brain 01.6 proof DAGs. No external code or extraction.
Usage: python dag_check.py <01.6-return.zip>
"""
import argparse
from collections import Counter, defaultdict
from functools import reduce
import gzip
import json
import operator
from zipfile import ZipFile


def members(z, filename):
    names = [k for k in z.namelist() if k.rsplit("/",1)[-1] == filename]
    if len(names) != 1:
        raise ValueError("Missing or ambiguous member " + filename)
    return z.read(names[0])


def read(z, basename):
    data = gzip.decompress(members(z, basename + ".jsonl.gz"))
    return [json.loads(row) for row in data.splitlines()]


def best(costs):
    cost = min(costs.values(), default=None)
    labels = {k for k,v in costs.items() if v == cost}
    return cost, labels, next(iter(labels)) if len(labels)==1 else None


def closure(leaves, rules, src, dst):
    # Diagnostic only. Rules mined from multiple completed proofs are not
    # an independent source of truth. No label outside the archive is assumed.
    d = {x:1 for x in leaves}
    changed = True
    while changed:
        changed = False
        starts = defaultdict(list)
        for (i,j,x),cost in d.items():
            starts[i].append((j,x,cost))
        for (i,j,x),c in list(d.items()):
            for k,y,h in starts[j]:
                if k==i or (x,y) not in rules:
                    continue
                key=i,k,rules[x,y]
                if c+h < d.get(key,float('inf')):
                    d[key] = c+h
                    changed = True
    return {x:v for (i,j,x),v in d.items() if (i,j)==(src,dst)}


def audit(z):
    key = lambda r:(r["episode"],r["donor"],r["completion"])
    rd = read(z,"readings")
    readings = {r["case"]:r for r in rd}
    forecasts = read(z,"forecasts")
    fc = {key(r):r for r in forecasts}
    rivals = read(z,"rivals")
    episodes = {p["episode"]:p for p in json.loads(members(z,"plan.json"))["episodes"]}
    count, errors = Counter(), Counter()
    changed = set()
    def check(name, ok):
        if not ok:
            errors[name] += 1
    check("unique_readings",len(rd)==len(readings))
    check("forecast_coverage",len(fc)==len(forecasts)==len(rivals)==480 and set(map(key,rivals))==set(fc))
    known = defaultdict(dict)
    for r in rivals:
        e = r["episode"]
        for n in r["decision"]["dag"]:
            for x,y,slot in n["alternatives"]:
                group = (e,slot,r["values"][slot] if slot is not None else None)
                w = n["node"][2]
                check("composition_conflict",known[group].setdefault((x[2],y[2]),w)==w)
    for r in rivals:
        e, donor, completion = key(r)
        f, raw, d = fc[key(r)], readings[donor], r["decision"]
        check("plan_completion",episodes[e]["completions"][completion]==r["values"])
        check("provenance",raw["canonical_root"]==f["canonical_root"])
        leaves={(x["source"],x["target"],x["word"]) for x in raw["emitted"]}
        costs, masks = {}, {}
        count["forecasts"]+=1
        for item in sorted(d["dag"], key=lambda n:n["cost"]):
            node=tuple(item["node"])
            count["nodes"]+=1
            check("key_unique",node not in costs)
            if not item["alternatives"]:
                count["leaves"]+=1
                check("valid_leaf",node in leaves and item["cost"]==1)
                masks[node]={0}
                costs[node]=1
                continue
            masks[node]=set()
            for a,b,slot in item["alternatives"]:
                count["alternatives"]+=1
                a,b=tuple(a),tuple(b)
                check("composition",a[1]==b[0] and (a[0],b[1])==node[:2])
                check("slot",slot in (None,0,1))
                check("children",a in costs and b in costs)
                combined=costs[a]+costs[b]
                check("cost",combined==item["cost"])
                costs[node]=combined
                flag=0 if slot is None else 1<<slot
                masks[node].update(x|y|flag for x in masks[a] for y in masks[b])
        src,dst=raw["question"]
        roots={n[2]:c for n,c in costs.items() if n[:2]==(src,dst)}
        check("roots",set(roots)=={k for k,t in d["terms"].items() if t is not None})
        for x,c in roots.items():
            count["finite_terms"]+=1
            m=masks[src,dst,x]
            may=reduce(operator.or_,m)
            must=reduce(operator.and_,m)
            expected=dict(cost=c,masks=sorted(m),may=may,must=must,union_witnessed=may in m)
            check("term",expected==d["terms"][x])
        cost,winners,answer=best(roots)
        status="no_path" if not winners else ("tie" if len(winners)>1 else "answered")
        count[status]+=1
        check("decision",(cost,winners,answer,status)==(d["cost"],set(d["cheapest"]),d["answer"],d["status"]))
        check("forecast",answer==f["answer"]==r["views"]["answers"]["11"])
        m=masks[src,dst,answer] if answer is not None else {0}
        may=reduce(operator.or_,m)
        check("slots",[j for j in (0,1) if may&(1<<j)]==f["slots"])
        count["winner_may_differs_from_must"]+=int(may!=reduce(operator.and_,m))
        count["winner_union_not_witnessed"]+=int(may not in m)
        for bits,out in r["views"]["answers"].items():
            active=int(bits[::-1],2)
            pruned={x:c for x,c in roots.items() if any(v&active==v for v in masks[src,dst,x])}
            disagreement=best(pruned)[2]!=out
            if disagreement:
                changed.add((e,donor,completion))
                count["pruning_would_falsely_report_no_path"]+=int(not pruned and out is not None)
            count["views"]+=1
            count["pruned_dag_differs"]+=int(disagreement)
            rules=dict(known[e,None,None])
            for j,v in enumerate(r["values"]):
                if bits[j]=="1":
                    rules.update(known[e,j,v])
            ext=closure(leaves,rules,src,dst)
            count["inferred_closure_view_differs"]+=int(best(ext)[2]!=out)
            count["inferred_closure_full_cost_map_differs"]+=int(bits=="11" and ext!=roots)
            count["extra_longer_proofs_match_view"]+=int(disagreement and out in ext and out in roots and best(ext)[2]==out and ext[out]>roots[out])
    count["pruning_affected_forecasts"]=len(changed)
    count["pruning_affected_distinct_donors"]=len({x[1] for x in changed})
    return dict(counts=dict(count),consistency_failures=dict(errors),
                limits="Checks exported direct facts, DAG structure, costs and masks. Closure tests use only compositions observed in the same episode, so missing rules can change the result. Matching output is not an independent rulebook or model replay. Pruning a minimal DAG may omit longer paths under ablation.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("return16")
    with ZipFile(parser.parse_args().return16) as z:
        result=audit(z)
    print(json.dumps(result,indent=2))
    if result["consistency_failures"]:
        raise SystemExit(1)
