"""Where R, C and U lose, in aliases: new wrong answers, whether the read links or the rule table is at fault. After scoring; nothing is changed."""
import sys; sys.path[:0]=["<WORK>/brain017/run"]
from common17 import *
from metrics17 import answers, grade
from collections import Counter, defaultdict
F,G=HERE,load(BASE/"sealed/gold.json"); T=load("<WORK>/brain014/export/mapping.local.json"); a=lambda x:T["word"].get(x,T["type"].get(x,x)) if isinstance(x,str) else x
eps={e["episode"]:e for e in load(F/"episodes.json")}; st=view_of(F); gold=G["stories"]
table={(t["episode"],t["case"],t["rules"]):t["answer"] for t in rows(F/"tables.jsonl")}; cases=defaultdict(list)
for s in load(F/"siblings.json"): cases[s["episode"]].append(s["id"])
out=[]
for r in rows(F/"runs.jsonl"):
    if r["checker"]=="truthful" and r["first"]=="rank" and r["second"] is None:
        n=r["episode"]; A=answers(r,table,cases[n]); truth=dict(enumerate(G["truth"][n]))
        for x,y in (("R","V"),("C","R"),("U","N"),("E+","R")):
            for c in cases[n]:
                g,h=grade(gold[c]["answer"],A[y][c]),grade(gold[c]["answer"],A[x][c])
                if g!=h and (g=="right" or h in("wrong","accepted")):
                    q=st(c)[1]; full=L.solve(st(c)[0],q,RULES)["answer"]; good=set(st(c)[0])>={tuple(e) for e in gold[c]["edges"]}
                    out.append(dict(contrast=x+" vs "+y,episode=n,lesson=r["snapshot"],grade=r["grade"],case=c,move=g+"->"+h,k=gold[c]["k"],all_true_links_read=good,extra_or_wrong_links=len(set(st(c)[0])-{tuple(e) for e in gold[c]["edges"]}),answer_with_true_rules_on_read_links=grade(gold[c]["answer"],full),served_rules_right=all(truth[int(j)]==v for j,v in (r["arms"][x if x in "RC" else "R"]["served"] if x!="U" else r["arms"]["U"]["lesson"]).items())))
save(BASE/"review/losses.json",out)
for o in out:
    if o["contrast"] in("R vs V","E+ vs R"): print(o)
print(Counter((o["contrast"],o["grade"],o["move"],o["answer_with_true_rules_on_read_links"]) for o in out))
for r in rows(F/"runs.jsonl"):
    if r["checker"]=="truthful" and r["first"]=="rank" and r["second"] is None and "clean" in r["kinds"] and r["arms"]["C"]["served"]!=r["arms"]["U"]["lesson"]:
        x=r["arms"]["C"]; q,y,z=x["asked"][1]; d=q.split(".")[0]; e=load(F/"locked.json")["episodes"][r["episode"]]["seen"]; w=e["where"].get(q,[d,*st(d)[1]])
        tl=L.solve([tuple(i) for i in gold[d]["edges"]],w[1:],RULES)["answer"]; print("clean hit by C",r["episode"],[a(i) for i in(y,z)],"extended","." in q,"table on true links says",a(tl),"read right",set(st(d)[0])=={tuple(i) for i in gold[d]["edges"]})
s=load(BASE/"sealed/search.json"); print(s["tree_and_table_disagree"])
