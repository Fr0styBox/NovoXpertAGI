"""Recount the corrected and superseded retrospective Brain 01.6 exports.
Usage: python old_check.py <01.6-return.zip> <01.5-return.zip>
No code or files are extracted from either return. Only aggregate data are printed.
"""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from math import isclose
from zipfile import ZipFile


def load(z, name):
    matches = [p for p in z.namelist() if p.split("/")[-1] == name]
    if len(matches) != 1:
        raise ValueError("Member missing or ambiguous: " + name)
    data = z.read(matches[0])
    if name.endswith(".gz"):
        data = gzip.decompress(data)
    if ".jsonl" in name:
        return [json.loads(line) for line in data.splitlines()]
    return json.loads(data)


def score(y, truth):
    return 0 if y is None else (1 if y == truth else -1)


def compare(x, y):
    a, b = x.keys(), y.keys()
    changed = {k for k in a & b if x[k] != y[k]}
    return dict(removed=len(a-b), added=len(b-a), changed=len(changed),
                common_unchanged=len(a & b)-len(changed))


def tally(items):
    by_arm = defaultdict(list)
    for row in items:
        if row["checker"] != "right" or not (row["alert"] and row["both_options"]):
            continue
        group = "clean" if "clean" in row["kinds"] else "stress"
        by_arm[(group, row["arm"])].append(row)
    result = defaultdict(dict)
    for (group, arm), rows in by_arm.items():
        if arm not in ("no check", "route", "rule first"):
            continue
        unique = {}
        for r in rows:
            key = r["snapshot"]
            if key in unique and unique[key] != r["sibling_net"]:
                raise ValueError("Heterogeneous downstream effect for same snapshot")
            unique[key] = r["sibling_net"]
        right = int(sum(r["index_right"] for r in rows))
        wrong = int(sum(r["index_wrong"] for r in rows))
        result[group][arm] = dict(scenarios=len(rows), indexes=len({r["index"] for r in rows}),
            snapshots=len(unique), episodes=len({r["episode"] for r in rows}),
            twin_pairs=len({r["twin"] for r in rows}), right=right, wrong=wrong,
            open=len(rows)-right-wrong, sibling_net=sum(r["sibling_net"] for r in rows),
            sibling_net_once_per_selected_snapshot=sum(unique.values()))
    return dict(result)


def main(z6,z5):
    def read(name):
        return load(z6, name+".jsonl.gz")
    def table(rows):
        out={}
        for r in rows:
            if r["set"] != "retrospective":
                continue
            key=(r["snapshot"],r["index"])
            if "arm" in r:
                key+=(r["arm"],r["checker"])
            if key in out:
                raise ValueError("Duplicate row")
            out[key]={k:v for k,v in r.items() if k!="superseded"}
        return out
    old, new, delta = {}, {}, {}
    for suffix in ("free","decisions","outcomes"):
        old[suffix]=table(read("index-"+suffix))
        new[suffix]=table(read("old-stories-corrected-"+suffix))
        delta[suffix]=compare(old[suffix],new[suffix])

    nat={r["case"]:r for r in load(z5,"natural-readings.jsonl.gz")}
    clashes=[r for r in load(z5,"clashes.jsonl.gz") if r["track"]=="natural"
             and None not in (r["old"],r["new"]) and r["old"]!=r["new"]]
    probes={(r["snapshot"],r["bank"]):r for r in read("probes")}
    full_only=sum(d["fact"] is not None and probes[sid,"joint"]["pick"] is not None
                  and probes[sid,"joint3"]["pick"] is None
                  for (sid,_),d in new["decisions"].items())
    siblings=defaultdict(Counter)
    for r in read("scores"):
        if r["arm"]=="accept":
            for state in ("before","after"):
                siblings[r["condition"]][state]+=score(r[state],r["reference"])
            siblings[r["condition"]]["size"]+=1

    errors=Counter()
    def check(name, test):
        if not test:
            errors[name]+=1

    check("key_coverage",new["free"].keys()==new["decisions"].keys()=={k[:2] for k in new["outcomes"]})
    check("outcomes_per_key",len(new["outcomes"])==21*len(new["free"]))
    for key,r in new["outcomes"].items():
        sid, index, arm, noise=key
        src=nat[index]
        truth=src["reference"]
        f=new["free"][key[:2]]
        d=new["decisions"][key[:2]]
        lesson=probes[sid, "joint3" if "bank of 3" in arm else "joint"]
        can_rule=lesson["pick"] is not None
        can_fact=d["fact"] is not None
        check("reference",truth==f["reference"]==r["reference"])
        check("old_new",f["old"]==r["before"]==d["study"]["old"] and f["new"]==d["study"]["new"])
        check("alert",d["alert"]==r["alert"])
        # The exported cohort flag refers to full-bank eligibility, even in short-bank arms.
        check("both_options",r["both_options"]==(can_fact and probes[sid,"joint"]["pick"] is not None))
        if arm=="no check":
            action="STOP"
        elif arm=="fact only":
            action="FACT" if can_fact else "STOP"
        elif arm.startswith("rule only"):
            action="RULE" if can_rule else "STOP"
        elif can_fact and r["alert"] and arm!="rule first":
            action="FACT"
        else:
            action="RULE" if can_rule else ("FACT" if can_fact else "STOP")
        check("action",action==r["action"])
        sib=siblings[sid]
        check("sibling_count",sib["size"]==12)
        keep=f["old"] if f["old"] is not None else f["new"]
        check("unchecked",r["unchecked"]==keep)
        negative=keep
        no_siblings=sib["after"]
        reply=None
        if action=="RULE":
            expected=lesson["expected"]
            actual=lesson["answer"]
            reply="YES" if actual==expected else "NO"
            negative=f["old"]
            no_siblings=sib["before"]
        elif action=="FACT":
            reply="YES" if d["fact"] in src["true"] else "NO"
            first,second=d["study"]["fact"]["after_no"]
            negative=first if first is not None else second
        check("direct_reply",reply==r["reply"])
        check("after_no",action=="STOP" or negative==r["after_no"])
        prob={"right":0,"flipped":1,"five":0.05}[noise]
        p_no=1-prob if reply=="NO" else (prob if reply=="YES" else 0)
        a,b=score(keep,truth),score(negative,truth)
        index_net=(1-p_no)*a+p_no*b
        sib_net=(1-p_no)*sib["after"]+p_no*no_siblings
        for field,val in (
            ("index_right",(1-p_no)*(a==1)+p_no*(b==1)),
            ("index_wrong",(1-p_no)*(a==-1)+p_no*(b==-1)),
            ("index_net",index_net),("sibling_net",sib_net),
            ("joint_net",index_net+sib_net)):
            check(field,isclose(val,r[field],abs_tol=1e-7))
    fresh=[r for r in read("index-outcomes") if r["set"]=="fresh" and r["arm"]=="route" and r["checker"]=="right"]
    return dict(delta=delta,
                corrected_distinct_indexes=len({k[1] for k in new["free"]}),
                old_clashes_015=dict(count=len(clashes),stories=len({r["id"] for r in clashes}),
                                     keep_correct=sum(r["old"]==r["reference"] for r in clashes),
                                     replace_correct=sum(r["new"]==r["reference"] for r in clashes)),
                both_options_for_full_bank_only=full_only,
                old_archive_stories=len(nat),
                corrected_rows_checked=len(new["outcomes"]),
                fresh_alert_and_both=sum(r["alert"] and r["both_options"] for r in fresh),
                superseded=tally(old["outcomes"].values()),
                corrected=tally(new["outcomes"].values()),
                consistency_failures=dict(errors),
                limits="Recounts exported alternatives and labels. No rerun of solver, reader, original cache or archive selection. The snapshot-once score is descriptive for the selected subset.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("return16")
    parser.add_argument("return15")
    args=parser.parse_args()
    with ZipFile(args.return16) as z6, ZipFile(args.return15) as z5:
        result=main(z6,z5)
    print(json.dumps(result,indent=2))
    if result["consistency_failures"]:
        raise SystemExit(1)
