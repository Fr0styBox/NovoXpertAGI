import io, contextlib, os
with contextlib.redirect_stdout(io.StringIO()): exec(open("<WORK>/brain017/review/recount_own.py").read())
ex = {}
for r in OUT:
    if "noise totals" in r["item"]:
        ks_ = set(r["mine"]) | set(r["stored"]); m = max(abs(r["mine"].get(k, 0) - r["stored"].get(k, 0)) for k in ks_)
        r["largest_difference"] = round(m, 4); ex[r["item"] + " largest difference"] = round(m, 4)
        ex[r["item"]] = {k: r["mine"][k] for k in r["mine"] if k.split()[0] in "RVU" and "safe" not in k}
    if "common failure" in r["item"] or "kept" in r["item"]: ex[r["item"]] = [r["mine"], r.get("disputed")]
def cells(gs, a, b, pred): return [(g["ep"], c) for g in gs for c in g["A"][a] if pred(gr(c, g["A"][b][c]) + "->" + gr(c, g["A"][a][c])) and g["A"][a][c] != g["A"][b][c]]
for a, b in (("R", "V"), ("R", "U"), ("C", "R"), ("E+", "V")):
    for m in ("open->right", "open->wrong", "wrong->right", "right->open"):
        c = cells(grp["mixed"], a, b, lambda z: z == m); ex[f"mixed {a} vs {b} {m} cells, distinct"] = [len(c), len(set(c))]
ex["slots earned per disputed mixed lesson"] = [len(g["o"]["R"]["cand"]) for g in grp["mixed"] if g["con"]]
ex["E+ slots served, all right?"] = [[len(g["o"]["R"]["E"]), all(EP[g["ep"]].truth[j] == v for j, v in g["o"]["R"]["E"].items())] for g in grp["mixed"]]
w = {}
for n, c in set(cells(grp["mixed"], "R", "V", lambda z: z == "open->wrong")):
    g0 = {tuple(e) for e in gold["stories"][c]["edges"]}; q = q_of(c)
    w[c] = dict(ep=n, missing=len(g0 - set(panel[c])), extra=len(set(panel[c]) - g0), full_table_on_read=gr(c, K.solve(sorted(panel[c]), *q, RULES)["answer"]), full_on_true=gr(c, K.solve(sorted(g0), *q, RULES)["answer"]), clean_U=gr(c, clean[n]["A"]["U"][c]))
ex["R vs V new wrong"] = w
ex["pairs"] = [[n, x.pair, len(x.W)] for n, x in EP.items()]
wr = Counter(); 
ex["clean C right->open"] = [len(set(cells(grp["clean"], "C", "R", lambda z: z == "right->open"))), [(g["ep"], EP[g["ep"]].where.get(g["o"]["Casked"][0], ["std"])[0] != "std", g["o"]["Casked"][1] != g["o"]["Casked"][2]) for g in grp["clean"] if "Casked" in g["o"]]]
ex["restart copies missing in used-name list"] = [f for f in ("brain01/run/e-items.json", "brain012/run/items.json", "brain013/run/items.json", "brain014/run/items.json", "brain015/run/items.json", "brain015/run/natural/items.json", "brain016/run/items.json", "brain016/rehearsal/run/items.json", "brain017/rehearsal/run/items.json") if not os.path.exists("<WORK>/" + f)]
fr = J("run/FROZEN.json")["files"]; ex["frozen files changed"] = [f for f, (h, s) in fr.items() if os.path.exists(R_ + f) and hashlib.sha256(open(R_ + f, "rb").read()).hexdigest() != h]; ex["frozen not found"] = [f for f in fr if not os.path.exists(R_ + f)][:5]
log = J("sealed/search.json"); ex["refusal log"] = dict(Counter(l["reason"] for l in log["log"])); ex["tree_table"] = log["tree_and_table_disagree"]
Z = J("review/recount.json"); Z["rows"] = OUT; Z["extra"] = norm(ex); json.dump(Z, open(R_ + "review/recount.json", "w"), indent=1)
for k, v in ex.items(): print(k, "|", v)
