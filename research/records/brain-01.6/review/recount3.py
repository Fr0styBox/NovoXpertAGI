"""Retrospective indexes: does the cache key (story, rules) without the slot pair explain every mismatch? Then the corrected table."""
src = open("<WORK>/brain016/review/recount2.py", encoding="utf-8").read()
cut = src.index("sc, fresh_ix = {}"); exec(src[:cut].replace("print({g:", "({g:"))
stl = lambda x, y: x if x is not None else y
shelf = sorted(old); first = {}; expect = {}; correct = {}
for n in d.plans:                                   # same visiting order as the lock
    for k, s in L["snapshots"].items(): pass
order = [k for n in d.plans for k in dict.fromkeys(t["id"] for t in L["attempts"][n] if t.get("id"))]
for k in order:
    s = L["snapshots"][k]; n = s["episode"]
    if not s["rules"] or not {"clean", "both, adaptive"} & set(s["kinds"]): continue
    rk = tuple(sorted(s["rules"].items()))
    for i in sorted(shelf, key=lambda i: tie("retro", n, i))[:90]:
        own = fact(i, n, s["rules"])
        got = first.setdefault((i, rk), (n, own))
        if got[1]["kind"] != "same": expect[f"{k}|{i}"] = got
        if own["kind"] != "same": correct[f"{k}|{i}"] = own
lk = {a: x for a, x in L["scenarios"].items() if x["set"] != "fresh"}
print("locked", len(lk), "predicted by the shared cache", len(expect), "same keys", set(lk) == set(expect))
for a in lk:
    if a in expect:
        o = expect[a][1]; x = lk[a]; C("locked retro rows explained by the shared cache", [o["old"], o["new"], o["kind"], o["fact"], o["alert"]], [x["study"]["old"], x["study"]["new"], x["study"]["kind"], x["fact"], x["alert"]], a)
alien = [a for a, (m, o) in expect.items() if d.eps[m]["pair"] != d.eps[L["snapshots"][a.split("|")[0]]["episode"]]["pair"]]
key = lambda o: [o["old"], o["new"], o["kind"], o["fact"], o["alert"]]
wrongrows = [a for a in lk if a not in correct or key(correct[a]) != key(expect[a][1])]
print("rows taken from another slot pair", len(alien), "locked rows wrong", len(wrongrows), "of them should not exist", len(set(lk) - set(correct)), "missing rows", len(set(correct) - set(lk)), "correct total", len(correct))
print("snapshots affected", {L["snapshots"][a.split('|')[0]]["episode"] + " " + G[a.split('|')[0]] for a in set(wrongrows) | (set(correct) - set(lk))})
def cells(src, name):
    rows = []
    for a, f in src.items():
        k, i = a.split("|"); ref = ogold[i]["answer"]; r = B[f"{k}|joint"]["pick"]; o = B[f"{k}|joint"]["outcome"]
        plain = stl(f["old"], f["new"]); x = dict(k=k, i=i, n=ep(k), alert=f["alert"], both=bool(f["fact"]) and bool(r), kind=f["kind"], old=f["old"], new=f["new"], ref=ref)
        def do(act):
            if act == "RULE" and o == "dispute": return f["old"], net(k, "before")
            if act == "FACT" and not stated(i, f["fact"]): return stl(*f["after"]), net(k, "accept")
            return plain, net(k, "accept")
        for arm, act in (("no check", "STOP"), ("fact only", "FACT" if f["fact"] else "STOP"), ("rule only", "RULE" if r else "STOP"), ("route", "FACT" if f["alert"] and f["fact"] else "RULE" if r else "FACT" if f["fact"] else "STOP"), ("rule first", "RULE" if r else "FACT" if f["fact"] else "STOP")):
            z = do(act); x[arm] = (val(z[0], ref), z[1], act)
        rows.append(x)
    out = {}
    for need, f in (("alert and both options", lambda x: x["alert"] and x["both"]), ("both options, no alert", lambda x: x["both"] and not x["alert"]), ("all changed answers", lambda x: True)):
        for g in ("stress", "clean"):
            r = [x for x in rows if f(x) and x["k"] in GR[g]]
            out[need, g] = {a: dict(n=len(r), index_net=sum(x[a][0] for x in r), sibling_net=sum(x[a][1] for x in r), joint_net=sum(x[a][0] + x[a][1] for x in r)) for a in ("no check", "fact only", "rule only", "route", "rule first")}
            if need[0] == "a" and "alert" in need: print(name, need, g, "n", len(r), "stories", len({x["i"] for x in r}), "twins", len({d.eps[x["n"]]["twin"] for x in r}), {a: (v["index_net"], v["joint_net"]) for a, v in out[need, g].items()}, "rule first - route: joint", level(d, [(x["n"], x["k"], sum(x["rule first"][:2]) - sum(x["route"][:2])) for x in r]), "index", level(d, [(x["n"], x["k"], x["rule first"][0] - x["route"][0]) for x in r]))
    cl = {g: [x for x in rows if x["kind"] == "clash" and (G[x["k"]] in ("wrong", "mixed") if g == "stress" else G[x["k"]] == "right")] for g in ("stress", "clean")}
    print(name, "clashes free: n, keep right, accept right", {g: (len(v), sum(x["old"] == x["ref"] for x in v), sum(x["new"] == x["ref"] for x in v)) for g, v in cl.items()})
    return out
a = cells({z: expect[z][1] for z in lk if z in expect}, "LOCKED")
for (need, g), v in a.items():
    for arm, r in v.items():
        m = M["retrospective_indexes"][need][g][arm]; C("my scoring of the locked retro rows against metrics", [r["n"], round(r["joint_net"], 2)], [m["n"], m["joint_net"]], (need, g, arm))
b = cells(correct, "CORRECTED")
for z in b: print("CORRECTED", z, {arm: (r["n"], r["index_net"], r["sibling_net"]) for arm, r in b[z].items()}, "| LOCKED", {arm: (r["n"], r["index_net"], r["sibling_net"]) for arm, r in a[z].items()})
print(json.dumps(C.out()), dict(C.ex), "seconds", round(time.time() - T0, 1))
json.dump(dict(parts=C.out(), seconds=round(time.time() - T0, 1), locked_rows=len(lk), wrong_rows=len(wrongrows), spurious=len(set(lk) - set(correct)), missing=len(set(correct) - set(lk)), corrected={" | ".join(k): v for k, v in b.items()}), open(R + "review/recount-3.json", "w"))
