import json, hashlib
from collections import Counter
B = "<WORK>/brain01/"
LEXG = {"son":("child","male"),"daughter":("child","female"),"father":("inv-child","male"),"mother":("inv-child","female"),"husband":("SO","male"),"wife":("SO","female"),
"brother":("sibling","male"),"sister":("sibling","female"),"grandson":("grand","male"),"granddaughter":("grand","female"),"grandfather":("inv-grand","male"),"grandmother":("inv-grand","female"),
"son-in-law":("in-law","male"),"daughter-in-law":("in-law","female"),"father-in-law":("inv-in-law","male"),"mother-in-law":("inv-in-law","female"),"nephew":("un","male"),"niece":("un","female"),"uncle":("inv-un","male"),"aunt":("inv-un","female")}
INV = {"child":"inv-child","inv-child":"child","sibling":"sibling","SO":"SO","grand":"inv-grand","inv-grand":"grand","un":"inv-un","inv-un":"un","in-law":"inv-in-law","inv-in-law":"in-law"}
WORD_OF = {v: k for k, v in LEXG.items()}
rows = [json.loads(l) for l in open(B+"run/fg/scored.jsonl", encoding="utf-8")]
labels = json.load(open(B+"sealed/fg-labels-scored.json", encoding="utf-8"))
items = {i["id"]: i for i in json.load(open(B+"run/fg-items.json", encoding="utf-8"))["scored"]}
def flags(rel):
    have = {(a, b): w for a, w, b in rel}
    return {(a, w, b) for a, w, b in rel if (b, a) not in have or LEXG[have[b, a]][0] != INV[LEXG[w][0]]}
n = Counter(); gset = set()
for r in rows:
    nm = r["names"]; truth = {tuple(e) for e in labels[r["id"]]["edges"]}; g = list(items[r["id"]]["genders"].values()); gset |= set(g)
    idx = {x: i for i, x in enumerate(nm)}
    T = {(idx[a], w, idx[b]) for a, w, b in truth if a in idx and b in idx}; n["truth_outside_names"] += len(truth) - len(T)
    # is gold inverse-closed?
    n["gold_flagged"] += len(flags(T))
    for arm in ("C", "G"):
        rel = {tuple(x) for x in r["arms"][arm]["rel"]}; fl = flags(rel)
        n[arm+"_flags"] += len(fl); n[arm+"_flags_false"] += len(fl - T); n[arm+"_flag_stories"] += bool(fl)
        n[arm+"_false_unflagged"] += len((rel - T) - fl); n[arm+"_false"] += len(rel - T); n[arm+"_missing"] += len(T - rel)
        # ask every flagged relation yes/no; no -> delete; yes and no compatible reverse -> write declared inverse (replacing an incompatible reverse)
        out = set(rel)
        for a, w, b in fl:
            if (a, w, b) not in T: out.discard((a, w, b))
        for a, w, b in fl:
            if (a, w, b) in T:
                out = {x for x in out if not (x[0] == b and x[2] == a)}
                out.add((b, WORD_OF[(INV[LEXG[w][0]], g[a])], a))
        n[arm+"_ask_false"] += len(out - T); n[arm+"_ask_missing"] += len(T - out); n[arm+"_ask_perfect"] += out == T; n[arm+"_ask_stillflag"] += len(flags(out))
        n[arm+"_perfect"] += rel == T
    c = {tuple(x) for x in r["arms"]["C"]["rel"]}; x = {tuple(y) for y in r["arms"]["G"]["rel"]}
    add = (x - c) - T; n["G_added_false"] += len(add); n["G_added_false_unflagged"] += len(add - flags(x))
    n["G_flag_stories_cleared"] += bool(flags(c)) and not flags(x); n["G_cleared_but_wrong"] += bool(flags(c)) and not flags(x) and x != T
    n["rand_tried_false"] += 0
print(dict(n), gset)
F = json.load(open(B+"run/F-FROZEN.json")); bad = [f for f, d in F["files"].items() if hashlib.sha256(open(B+f, "rb").read()).hexdigest() != d]
print("frozen files", len(F["files"]), "changed", bad)
