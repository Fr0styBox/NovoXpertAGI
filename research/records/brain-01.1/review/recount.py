import json, sys
from math import comb
from collections import Counter
B = "<WORK>/brain01/"
LEX = {"son":"child","daughter":"child","father":"inv-child","mother":"inv-child","husband":"SO","wife":"SO","brother":"sibling","sister":"sibling",
 "grandson":"grand","granddaughter":"grand","grandfather":"inv-grand","grandmother":"inv-grand","son-in-law":"in-law","daughter-in-law":"in-law",
 "father-in-law":"inv-in-law","mother-in-law":"inv-in-law","nephew":"un","niece":"un","uncle":"inv-un","aunt":"inv-un"}
INV = {"child":"inv-child","inv-child":"child","sibling":"sibling","SO":"SO","grand":"inv-grand","inv-grand":"grand","un":"inv-un","inv-un":"un","in-law":"inv-in-law","inv-in-law":"in-law"}
rows = [json.loads(l) for l in open(B+"run/fg/scored.jsonl", encoding="utf-8")]
labels = json.load(open(B+"sealed/fg-labels-scored.json", encoding="utf-8"))
items = json.load(open(B+"run/fg-items.json", encoding="utf-8"))["scored"]
scores = json.load(open(B+"run/fg/scores.json", encoding="utf-8"))
assert [r["id"] for r in rows] == [i["id"] for i in items] and len(rows) == 900
assert all(list(i["genders"]) == r["names"] for i, r in zip(items, rows)), "names order"
def p2(g, l):
    n = g + l
    return 1.0 if not n else min(1.0, 2*sum(comb(n, i) for i in range(min(g, l)+1))/2**n)
def state(ans, target):
    return "abstained" if ans[1] != "answered" else "correct" if ans[0] == target else "wrong"
arms = list(rows[0]["arms"])
T = {a: Counter() for a in arms}; moves = {a: Counter() for a in arms}; nets = {a: [] for a in arms}
flag = Counter(); dup = 0; flagmis = 0; byk = {4: Counter(), 8: Counter()}
gd = Counter()
for r in rows:
    nm = r["names"]; truth = {tuple(e) for e in labels[r["id"]]["edges"]}; tgt = labels[r["id"]]["target"]
    N = lambda rel: {(nm[a], w, nm[b]) for a, w, b in rel}
    crel = [tuple(x) for x in r["arms"]["C"]["rel"]]
    c = N(crel); cs = state(r["arms"]["C"]["answer"], tgt)
    T["C"]["missing"] += len(truth - c); T["C"]["false"] += len(c - truth); T["C"]["rel"] += len(c)
    # graph flag, own code
    pairs = Counter((a, b) for a, w, b in crel); dup += sum(v > 1 for v in pairs.values())
    have = {}
    for a, w, b in crel: have.setdefault((a, b), set()).add(w)
    fl = {(a, w, b) for a, w, b in crel if (b, a) not in have or all(LEX[x] != INV[LEX[w]] for x in have[(b, a)])}
    if len(fl) != r["flags"]: flagmis += 1
    fn = N(fl); false = c - truth
    flag["flagged"] += len(fn); flag["flagged_false"] += len(fn & false); flag["false"] += len(false)
    flag["stories_flagged"] += bool(fn); flag["stories_false"] += bool(false); flag["stories_false_flagged"] += bool(fn & false)
    flag["stories_flag_only_true"] += bool(fn) and not (fn & false); flag["stories_false_noflag"] += bool(false) and not (fn & false)
    flag["stories_missing"] += bool(truth - c); flag["stories_anyerr"] += bool(false or truth - c)
    flag["stories_anyerr_flagged"] += bool(false or truth - c) and bool(fn)
    flag["norev"] += sum((b, a) not in have for a, w, b in fl); 
    flag["flag>6 stories"] += len(fl) > 6
    k = r["k"]; byk[k]["flagged"] += len(fn); byk[k]["ff"] += len(fn & false); byk[k]["false"] += len(false); byk[k]["n"] += 1
    byk[k]["Ccorrect"] += cs == "correct"; byk[k]["Cwrong"] += cs == "wrong"
    flag["Cwrong_flagged"] += cs == "wrong" and bool(fn); flag["Cwrong"] += cs == "wrong"; flag["Cabst"] += cs == "abstained"
    flag["Cabst_flagged"] += cs == "abstained" and bool(fn); flag["Ccorrect_flagged"] += cs == "correct" and bool(fn)
    if N(set(crel) - fl) != N(r["arms"]["G-down"]["rel"]): gd["gdown_mismatch"] += 1
    for a in arms:
        x = N(r["arms"][a]["rel"]); t = T[a]
        rec, frm, lost, fadd = len((x-c) & truth), len((c-x) - truth), len((c-x) & truth), len((x-c) - truth)
        t["recovered"] += rec; t["false_removed"] += frm; t["true_lost"] += lost; t["false_added"] += fadd
        net = rec + frm - lost - fadd; nets[a].append(net)
        t["better"] += net > 0; t["worse"] += net < 0; t["changed"] += x != c; t["cells"] += r["arms"][a]["cells"] > 0
        s = state(r["arms"][a]["answer"], tgt); t[s] += 1
        t["lost_true_stories"] += lost > 0; t["better_but_lost_true"] += net > 0 and lost > 0; t["zero_net_changed"] += net == 0 and x != c
        t["final_missing"] += len(truth - x); t["final_false"] += len(x - truth); t["perfect"] += x == truth
        if s != cs: moves[a][cs + " to " + s] += 1
    t = T["G"]; t["accepted"] += r["accepted"]; T["G-rand"]["accepted"] += r["rand_accepted"]
    t["flag_stories_accepted"] += r["accepted"] > 0; T["G-rand"]["rand_stories"] += r["rand_accepted"] > 0
    gd["rand_eligible"] += bool(fl) and len(crel) > len(fl); gd["rand_picks"] += min(len(fl), len(crel) - len(fl)); gd["g_tried"] += min(len(fl), 6)
    gd["rand_picks_capped"] += min(min(len(fl), len(crel) - len(fl)), 6)
    gd["unflagged_false"] += len(false - fn); gd["unflagged"] += len(c) - len(fn)
mis = []
key = {"better":"stories_better","worse":"stories_worse","recovered":"recovered","false_removed":"false_removed","true_lost":"true_lost","false_added":"false_added",
       "correct":"correct","wrong":"wrong","changed":"stories_changed","cells":"stories_with_changed_cells"}
for a in arms:
    t = T[a]; s = scores["arms"][a]
    for mine, theirs in key.items():
        if t[mine] != s[theirs]: mis.append((a, theirs, t[mine], s[theirs]))
    if dict(moves[a]) != s["answers"]: mis.append((a, "answers", dict(moves[a]), s["answers"]))
    if round(p2(t["better"], t["worse"]), 5) != s["p"]: mis.append((a, "p", p2(t["better"], t["worse"]), s["p"]))
    print(a, {k: t[k] for k in ("better","worse","recovered","false_removed","true_lost","false_added","correct","wrong","abstained","changed","cells","lost_true_stories","better_but_lost_true","zero_net_changed","final_missing","final_false","perfect")}, "p=%.3g" % p2(t["better"], t["worse"]), dict(moves[a]))
for name, s in scores["pairs"].items():
    a, b = name.split(" against ")
    up = sum(x > y for x, y in zip(nets[a], nets[b])); dn = sum(x < y for x, y in zip(nets[a], nets[b]))
    print(name, up, dn, "p=%.3g" % p2(up, dn))
    if (up, dn) != (s["better"], s["worse"]) or round(p2(up, dn), 5) != s["p"]: mis.append((name, up, dn, s))
if (T["C"]["missing"], T["C"]["false"]) != (scores["raw_missing"], scores["raw_false"]): mis.append(("raw", T["C"]["missing"], T["C"]["false"]))
if flag["stories_flagged"] != scores["flagged_stories"]: mis.append(("flagged_stories", flag["stories_flagged"]))
print("C relations", T["C"]["rel"], "missing", T["C"]["missing"], "false", T["C"]["false"])
print("FLAG", dict(flag)); print("dup pairs", dup, "flag count mismatches vs jsonl", flagmis, dict(gd))
print("byk", {k: dict(v) for k, v in byk.items()})
print("G accepted", T["G"]["accepted"], T["G"]["flag_stories_accepted"], "rand", T["G-rand"]["accepted"], T["G-rand"]["rand_stories"])
print("verdicts", scores["verdicts"]); print("MISMATCHES", mis)
