from recount_lib import *
T0 = time.time(); d = data(); C = Count(); L, S = d.L, rd(R + "run/scores.json")
J = lambda x: json.loads(json.dumps(x))
# 1 forecasts, recomputed for every plan entry
fc, fa = {}, {}
for n, p in d.plans.items():
    e = d.eps[n]
    for u, f in p["forecasts"].items():
        ed, q, _ = view(d.items, d.read, u); mine = []
        for w in d.worlds[n]:
            t = table_of(e["pair"], dict(enumerate(w))); mine.append(slots_used(ed, q, t, e["pair"]))
        fc[u] = mine; fa[u] = [a for a, _ in mine]
        for i, (a, s) in enumerate(mine):
            C("1 forecast answer", a, f[i][0], (u, i)); C("1 forecast slots", sorted(s), f[i][1], (u, i))
print("1", round(time.time() - T0, 1), flush=True)
# 2 gate
for n, tried in L["attempts"].items():
    W, truth = d.worlds[n], d.truth[n]; pr = d.plans[n]["prior"]
    for t in tried:
        if not t["receipts"]: continue
        al, ru = gate(t["receipts"], fc, W, d.roots)
        C("2 gate rules", {str(j): v for j, v in ru.items()}, t["rules"], t["id"]); C("2 gate surviving completions", al, t["alive"], t["id"])
        C("2 grade", grade(ru, truth), t["grade"], t["id"]); C("2 snapshot id", tie("snapshot", n, sorted(t["receipts"]))[:12], t["id"])
        if t["kind"] == "both, adaptive": C("2 false receipts follow one completion", [fa[u][t["world"]] for u, _ in t["receipts"]], [y for _, y in t["receipts"]], t["id"])
        if t["kind"].startswith("clean"): C("2 clean receipts are true", [d.check[u] for u, _ in t["receipts"]], [y for _, y in t["receipts"]])
        if t["kind"] == "clean" and len(t["receipts"]) > 1: C("2 clean pick", t["receipts"][1][0], d.plans[n]["warm"]["trace"]["pick"])
G = {}
for k, s in L["snapshots"].items():
    al, ru = gate(s["receipts"], fc, d.worlds[s["episode"]], d.roots); G[k] = grade(ru, d.truth[s["episode"]]); C("2 snapshot rules", {str(j): v for j, v in ru.items()}, s["rules"], k)
# 3 probes
B = {}; pr_rows = {(p["snapshot"], p["bank"]): p for p in S["probes"]}
live = {k: s for k, s in L["snapshots"].items() if s["rules"]}
for k, s in live.items():
    n = s["episode"]; p, o = d.plans[n], d.plans[d.twin[n]]; used = {u for u, _ in s["receipts"]}; spent = {d.roots[u] for u in used}
    left = [u for u in p["menu"] if u not in used]; peer = sorted([o["prior"], *o["menu"]], key=lambda u: tie("peer", n, u))[:3]
    ru = {int(j): v for j, v in s["rules"].items()}
    for b, ids in dict(leftover=left, fresh=p["bank"], peer=peer, joint=left + peer, joint3=sorted(left + peer, key=lambda u: tie("joint3", k, u))[:3]).items():
        rows = probe_list(ru, ids, fa, d.worlds[n], d.roots, spent); t = s["probes"][b]
        C("3 bank", sorted(ids), t["bank"], (k, b)); C("3 eligible list, order, expected, separates", [list(r) for r in rows], [[x["uid"], x["expected"], x["separates"], x["rivals"]] for x in t["eligible"]], (k, b))
        pick = rows[0] if rows else None; C("3 pick", pick and pick[0], t["pick"], (k, b))
        out = "stop" if not pick else "match" if d.check[pick[0]] == pick[1] else "dispute"; C("3 outcome against checker", out, pr_rows[k, b]["outcome"], (k, b))
        B[k, b] = dict(rows=[list(r) for r in rows], ids=ids, pick=pick and pick[0], expected=pick and pick[1], outcome=out)
# 4 siblings
theirs = {}
for l in open(R + "run/siblings.jsonl"):
    r = json.loads(l)
    if r["readout"] in ("accept", "keep"): theirs[r["snapshot"], r["case"], r["readout"]] = r
A = {}
for k, s in live.items():
    n = s["episode"]; t0, t1 = partial(d.eps[n]["pair"]), tab(d, n, s["rules"]); A[k] = {}
    for i in d.sib[n]:
        ed, q, _ = view(d.items, d.read, i); (x, cx), (y, cy) = solve(ed, q, t0), solve(ed, q, t1); ref = d.gold[i]["answer"]
        A[k][i] = dict(before=x, accept=y, keep=x if x is not None else y, ref=ref, role=d.gold[i]["role"])
        for ro in ("accept", "keep"):
            r = theirs.pop((k, i, ro)); C("4 sibling before", x, r["before"], (k, i)); C("4 sibling after, " + ro, A[k][i][ro], r["after"], (k, i)); C("4 move, " + ro, move(x, A[k][i][ro], ref), r["move"], (k, i)); C("4 costs", [cx, cy], [r["old_cost"], r["new_cost"]], (k, i)); C("4 reference", ref, r["reference"])
C("4 rows left over", len(theirs), 0)
# 6 store
O = rd(R + "run/outcome.json")
for b, k in O["snapshots"].items():
    for i in O["ask"][b]["after"]:
        m = A[k][i]
        for part, field, w in (("ask", "after", "accept"), ("ask", "before", "before"), ("ask_quarantined", "after", "before"), ("ask_restored", "after", "accept"), ("ask_withdrawn", "after", "before")): C("6 store " + part + " " + field, O[part][b][field][i]["answer"], m[w], (b, i))
    C("6 store asked every sibling", sorted(O["ask"][b]["after"]), sorted(d.sib[b.split(".")[0]])); C("6 teacher attempts", O["ask"][b]["teacher_attempts"], 0)
json.dump(dict(fa=fa, fcslots={u: [sorted(s) for _, s in v] for u, v in fc.items()}, grade=G, bank={f"{k}|{b}": v for (k, b), v in B.items()}, sib=A), open(R + "review/recount-mid.json", "w"))
print(json.dumps(C.out(), indent=0)); print(dict(C.ex)); print("seconds", round(time.time() - T0, 1))
json.dump(dict(parts=C.out(), seconds=round(time.time() - T0, 1)), open(R + "review/recount-1.json", "w"))
