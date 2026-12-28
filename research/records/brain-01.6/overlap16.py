import sys; sys.path[:0]=["<WORK>/brain016/run"]
from common16 import *
from collections import Counter,defaultdict
g=load(SEALED/"gold.json")["stories"]; ty=lambda w:K.LEXICON[w][0]
LEARN={"prior","menu","bank"}; out=Counter(); ep=defaultdict(lambda:defaultdict(list))
for i,x in g.items(): ep[x["episode"]]["learn" if x["role"] in LEARN else "sib" if x["role"] in("open","exposed","unaffected","unsupported") else "index"].append(x)
norm=lambda ws:min(tuple(ws),tuple(K.INVERSE_TYPE[t] for t in reversed(ws)))
for e,d in ep.items():
    for s in d["sib"]:
        a=tuple(s["words"]); L=[tuple(z["words"]) for z in d["learn"]]
        out["siblings"]+=1; out["same ordered relation words as a learning or bank story"]+=a in L
        out["same ordered relation types, either direction"]+=norm([ty(w) for w in a]) in {norm([ty(w) for w in l]) for l in L}
        tri=lambda ws:{tuple(ty(w) for w in ws[m:m+3]) for m in range(len(ws)-2)}
        out["share three consecutive relation types with one"]+=any(tri(a)&tri(l) for l in L)
out["households used twice"]=0; items=load(HERE/"items.json"); out["households used twice"]=len(items)-len({frozenset(i["people"]) for i in items})
save(BASE/"review/overlap.json",dict(out)); print(dict(out))
