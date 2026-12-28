"""Retrospective look at the finished 900 stories (Brain 01.1, arm C). No model. Descriptive only."""
import sys,json
sys.path[:0]=["<WORK>/brain012/kit","<WORK>/brain01/run"]; sys.dont_write_bytecode=True
from common import *
from collections import Counter
from trace_nt3 import trace,probes,tier
from audit_visibility import text_index,lacks_cue
K,G,rules,pool,names=resources()
L=load("<WORK>/brain01/sealed/fg-labels-scored.json"); I={i["id"]:i for i in load("<WORK>/brain01/run/fg-items.json")["scored"]}
tot={}
for l in open("<WORK>/brain01/run/fg/scored.jsonl",encoding="utf-8"):
    r=json.loads(l); it=I[r["id"]]; n=r["names"]; g=[it["genders"][x] for x in n]; c=tot.setdefault(it["k"],Counter())
    C=frozenset((a,b,w) for a,w,b in map(tuple,r["arms"]["C"]["rel"])); gold={(n.index(a),n.index(b),w) for a,w,b in L[r["id"]]["edges"]}
    q=tuple(n.index(x) for x in it["question"]); target=L[r["id"]]["target"]
    inv=lambda e:(e[1],e[0],K.inverse_word(e[2],g[e[0]])); solve=lambda es:K.solve(sorted(es),*q,rules); comp=lambda a,b:K.compose(a,b,rules)
    tr=trace(C,q,comp,solve); ps=probes(C,tr,inv,solve); base=tr.outcome["answer"]
    if [base,tr.outcome["status"]]!=r["arms"]["C"]["answer"]: c["MISMATCH"]+=1
    c["stories"]+=1; state="ok" if base==target else ("wrong" if base else tr.outcome["status"]); c[state]+=1
    idx=text_index(it["text"],n,K.LEXICON); pair={(a,b):w for a,b,w in C}
    for a,b,w in C:
        rev=pair.get((b,a)); al=rev is None or K.LEXICON[rev][0]!=K.INVERSE_TYPE[K.LEXICON[w][0]]; cue=lacks_cue(idx,(a,b),w,K.LEXICON,K.INVERSE_TYPE); bad=(a,b,w) not in gold
        c["dir"]+=1; c["dir_alert"]+=al; c["dir_alert_false"]+=al and bad
        if not al: c["hidden_false"]+=bad; c["cue_on_consistent"]+=cue; c["cue_on_consistent_false"]+=cue and bad
    fixes=set()
    for grp,p in ps.items():
        t=tier(tr,grp,p); valid=grp<=gold; after=p["yes" if valid else "no"]["answer"]; c["canon"]+=1
        al=any(pair.get((b,a)) is None or K.LEXICON[pair[b,a]][0]!=K.INVERSE_TYPE[K.LEXICON[w][0]] for a,b,w in grp&C); cu=any(lacks_cue(idx,(a,b),w,K.LEXICON,K.INVERSE_TYPE) for a,b,w in grp&C)
        c[f"tier{t}"]+=1; c["H_alert_canon"]+=al or cu; c["inv_alert_canon"]+=al
        if t: c[f"tier{t}_claim_false"]+=not valid; c[f"tier{t}_with_H_alert"]+=al or cu; c[f"tier{t}_{'gain' if base!=target and after==target else 'loss' if base==target and after!=target else 'same'}"]+=1
        if base!=target and after==target: fixes.add(t); 
    if base!=target:
        c["bad_story_one_check_fixes"]+=bool(fixes)
        und=lambda s:{frozenset((a,b)) for a,b,_ in s}
        c["bad_story_with_absent_pair"]+=bool(und(gold)-und(C))
        c["abst_with_absent_pair"]+=base is None and bool(und(gold)-und(C)); c["abst_fixable_by_one_check"]+=base is None and bool(fixes)
for k,c in tot.items(): print(k,json.dumps(dict(c)))
