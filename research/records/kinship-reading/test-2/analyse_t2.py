import json, glob, collections, sys
R = [json.load(open(f)) for f in sorted(glob.glob("runs/*/result.json"))]
arms = ["NAIVE", "v1_STRUCT", "v2_STRUCT", "v2_LEX", "v2_GOLD"]
summ = {}
for r in R:
    k = f"{'ERGT' if r['kind']=='ergt' else 'Transformer'}/seed{r['seed']}"
    summ[k] = {"train_seconds": r["train_seconds"], "parameters": r["parameters"], "final_loss": r["log"][-1], "panels": {}}
    for p, v in r["panels"].items():
        summ[k]["panels"][p] = {"n": v["n"], "graph_exact": v["graph_exact"], "struct_fires": v["struct_fires"], "lex_fires": v["lex_fires"],
            **{a: {o: v.get(f"{a}:{o}", 0) for o in ("correct", "wrong_accept", "abstain")} for a in arms}}
for k, v in summ.items():
    print(k, v["train_seconds"])
    for p, x in v["panels"].items():
        print("  ", p, "graph", x["graph_exact"], "| " + " | ".join(f"{a} {x[a]['correct']}/{x[a]['wrong_accept']}/{x[a]['abstain']}" for a in arms))
json.dump(summ, open("t2_summary.json", "w"), indent=1)
