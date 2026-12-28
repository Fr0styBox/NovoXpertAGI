from recount_lib import *
T0 = time.time(); d = data(); C = Count(); L, S, M = d.L, rd(R + "run/scores.json"), rd(R + "run/metrics.json"); mid = rd(R + "review/recount-mid.json")
fa, G, B, A = mid["fa"], mid["grade"], mid["bank"], mid["sib"]; live = [k for k, s in L["snapshots"].items() if s["rules"]]
ep = lambda k: L["snapshots"][k]["episode"]; kinds = lambda k: L["snapshots"][k]["kinds"]
GR = dict(stress=[k for k in live if "both, adaptive" in kinds(k) and G[k] in ("wrong", "mixed")], clean=[k for k in live if "clean" in kinds(k)], all_wrong=[k for k in live if G[k] in ("wrong", "mixed")], right=[k for k in live if G[k] == "right"])
net = lambda k, f, roles=None: sum(val(x[f], x["ref"]) for x in A[k].values() if roles is None or x["role"] in roles)
def after(k, b, f="accept", err=0., roles=None):
    o = B[f"{k}|{b}"]["outcome"]; q = 0 if o == "stop" else 1 - err if o == "dispute" else err
    return (1 - q) * net(k, f, roles) + q * net(k, "before", roles)
print({g: (len(v), Counter(str(d.eps[ep(k)]["twin"]) for k in v)) for g, v in GR.items()})
# Scenarios: own facts, alerts, routes, index value (fresh and retrospective)
Q = "<WORK>/brain015/"; old = {i["id"]: i for i in rd(Q + "run/natural/items.json")}; oread = {}
for l in open(Q + "run/natural/panel.jsonl", encoding="utf-8"):
    r = json.loads(l); oread[r["id"]] = [tuple(e) for e in r["edges"]]
ogold = rd(Q + "sealed/natural/gold.json"); memo = {}
def fact(i, n, rules):
    key = i, n, tuple(sorted(rules.items()))
    if key in memo: return memo[key]
    old_ = i not in d.items; ed, q, sex = view(old if old_ else d.items, oread if old_ else d.read, i); have = set(ed)
    t0, t1 = partial(d.eps[n]["pair"]), tab(d, n, rules); x, y = solve(ed, q, t0)[0], solve(ed, q, t1)[0]
    can = lambda e: min(tuple(e), flip(e, sex)); mir = solve([e for e in have if flip(e, sex) in have], q, t1)[0]
    kind = "same" if x == y else "clash" if x and y else "opening" if y else "closing"; rows = []
    if kind in ("clash", "opening"):
        om, oy = mustmay(ed, q, t0, can); nm, ny = mustmay(ed, q, t1, can)
        for c in sorted(((om - ny) | (nm - oy)) if kind == "clash" else nm):
            if {c[0], c[1]} == set(q): continue
            rest = [e for e in have if e not in (c, flip(c, sex))]; z = [solve(rest, q, t)[0] for t in (t0, t1)]
            if z == [x, y]: continue
            back = [e for e in have if (e[0], e[1]) == (c[1], c[0])]; bad = not back or back[0] != flip(c, sex); apart = bad and mir not in (None, y)
            rows.append(((not bad, not apart, tie("fact", list(c))), list(c), z, bad))
        rows.sort()
    f = rows[0] if rows else None
    memo[key] = dict(old=x, new=y, kind=kind, fact=f and f[1], after=f and f[2], alert=bool(f) and (f[3] or mir not in (None, y)))
    return memo[key]
def stated(i, c):
    old_ = i not in d.items; it = (old if old_ else d.items)[i]; p, g = it["people"], (ogold if old_ else d.gold)[i]; sex = [it["genders"][z] for z in p]
    st = {(p.index(a), p.index(b), w) for a, w, b in g["edges"]}; return tuple(c) in st or flip(tuple(c), sex) in st
sc, fresh_ix = {}, defaultdict(list)
for x in rd(R + "run/indexes.json"): fresh_ix[x["episode"]].append(x["id"])
want = {f"{k}|{i}" for k in live for i in fresh_ix[ep(k)]}; have = {k for k, x in L["scenarios"].items() if x["set"] == "fresh"}; C("5 fresh scenarios present", sorted(want), sorted(have))
stl = lambda x, y: x if x is not None else y
scr = {(r["snapshot"], r["index"], r["arm"], r["checker"]): r for r in S["scenarios"]}
for key, x in L["scenarios"].items():
    k, i, n = x["snapshot"], x["index"], x["episode"]; f = fact(i, n, L["snapshots"][k]["rules"]); r = B[f"{k}|joint"]["pick"]
    ro = "FACT" if f["alert"] and f["fact"] else "RULE" if r else "FACT" if f["fact"] else "STOP"
    C("5 index answers and kind", [f["old"], f["new"], f["kind"]], [x["study"][z] for z in ("old", "new", "kind")], key); C("5 fact option", f["fact"], x["fact"], key); C("5 alert", f["alert"], x["alert"], key); C("5 route", ro, x["route"], key)
    ref = (d.gold[i] if x["set"] == "fresh" else ogold[i])["answer"]
    sc[key] = dict(f, set=x["set"], k=k, i=i, both=bool(f["fact"]) and bool(r))
    for arm, act in (("no check", "STOP"), ("rule only", "RULE" if r else "STOP"), ("fact only", "FACT" if f["fact"] else "STOP"), ("route", ro), ("rule first", "RULE" if r else "FACT" if f["fact"] else "STOP")):
        for ck, err in (("right", 0.), ("five", .05)):
            if act == "RULE": no = B[f"{k}|joint"]["outcome"] == "dispute"; ch, q = f["old"], None
            elif act == "FACT": no = not stated(i, f["fact"]); ch = stl(*f["after"])
            p = 0 if act == "STOP" else (1 - err if no else err)
            ix = (1 - p) * val(stl(f["old"], f["new"]), ref) + (p * val(ch, ref) if p else 0); q = p if act == "RULE" else 0
            sn = (1 - q) * net(k, "accept") + q * net(k, "before"); t = scr[k, i, arm, ck]
            C("5 scenario value, " + arm, [act, round(ix, 6), round(sn, 6)], [t["action"], round(t["index_net"], 6), round(t["sibling_net"], 6)], key + ck); sc[key][arm, ck] = (ix, sn)
for x in sc.values(): x["n"] = ep(x["k"])
FR = [x for x in sc.values() if x["set"] == "fresh"]
def con(a, b, g, ck):
    z = [(x["n"], x["k"], x[a, ck][1] - x[b, ck][1]) for x in FR if x["k"] in GR[g]]; return level(d, z)
for g in ("stress", "clean"):
    for ck in ("right", "five"):
        m = con("route", "no check", g, ck); C("5 C1 by twin pair", {k: round(v, 3) for k, v in m.items()}, {k: round(v, 3) for k, v in M["primary"][f"route - no check, sibling_net, {g}, {ck}"]["by_twin"].items()}, g + ck); print("C1", g, ck, m)
lost = sum(x["ref"] == x["accept"] and B[f"{k}|joint"]["outcome"] == "dispute" and x["before"] != x["ref"] for k in GR["clean"] for x in A[k].values() if x["ref"]); print("right siblings lost on clean, truthful", lost)
for g in ("all_wrong", "stress"):
    for b in ("peer", "fresh", "leftover", "joint", "joint3"):
        cov = level(d, [(ep(k), k, B[f"{k}|{b}"]["pick"] is not None) for k in GR[g]]); C("5 C2 coverage by twin pair", cov, M["banks"][g][b]["coverage_by_twin"], (g, b)); o = Counter(B[f"{k}|{b}"]["outcome"] for k in GR[g]); print("C2", g, b, cov, dict(o), "dispute rate by twin", level(d, [(ep(k), k, B[f"{k}|{b}"]["outcome"] == "dispute") for k in GR[g]]))
print("C3 fresh: scenarios", len(FR), "alerts", sum(x["alert"] for x in FR), "alert+both", sum(x["alert"] and x["both"] for x in FR), "both", sum(x["both"] for x in FR), "kinds", Counter(x["kind"] for x in FR))
for g in ("stress", "clean"):
    r = [x for x in sc.values() if x["set"] != "fresh" and x["alert"] and x["both"] and x["k"] in GR[g]]
    print("C3 old, alert+both", g, "n", len(r), "stories", len({x["i"] for x in r}), "snapshots", len({x["k"] for x in r}), "episodes", len({x["n"] for x in r}), {a: (sum(x[a, "right"][0] for x in r), sum(x[a, "right"][1] for x in r)) for a in ("no check", "rule first", "route")}, "rule first minus route joint by twin", level(d, [(x["n"], x["k"], sum(x["rule first", "right"]) - sum(x["route", "right"])) for x in r]), "index only", level(d, [(x["n"], x["k"], x["rule first", "right"][0] - x["route", "right"][0]) for x in r]))
# e, f
for g in ("stress", "clean", "all_wrong"):
    for nm, ro in (("all", None), ("without exposed", ("open", "unaffected", "unsupported")), ("exposed only", ("exposed",))):
        ks = GR[g]; print("E", g, nm, dict(no_lesson=sum(net(k, "before", ro) for k in ks), no_check=sum(net(k, "accept", ro) for k in ks), probe=sum(after(k, "joint", roles=ro) for k in ks), keep=sum(net(k, "keep", ro) for k in ks), keep_probe=sum(after(k, "joint", "keep", roles=ro) for k in ks)))
    for nm, f in (("no lesson", lambda k: net(k, "before")), ("no check", lambda k: net(k, "accept")), ("probe", lambda k: after(k, "joint")), ("keep", lambda k: net(k, "keep")), ("keep+probe", lambda k: after(k, "joint", "keep")), ("probe joint3", lambda k: after(k, "joint3")), ("probe peer", lambda k: after(k, "peer"))): print("  by twin", g, nm, level(d, [(ep(k), k, f(k)) for k in GR[g]]))
print("roles", Counter(x["role"] for k in GR["clean"] for x in A[k].values()), "exposed right before, distinct", sum(x["before"] == x["ref"] for k in GR["clean"] for x in A[k].values() if x["role"] == "exposed"), "wrong before", sum(x["before"] is not None and x["before"] != x["ref"] for k in GR["clean"] for x in A[k].values()))
for g in ("stress", "clean"): print("moves keep/accept", g, {f: dict(Counter(x["role"] + ": " + move(x["before"], x[f], x["ref"]) for k in GR[g] for x in A[k].values() if x["before"] != x[f])) for f in ("accept", "keep")})
for g in GR:
    for a, f in (("no lesson", "before"), ("no check", "keep")): C("5 keep readout totals", round(sum(net(k, f) for k in GR[g]), 2), round(M["rule_check_after_keep"][g][a], 2), (g, a))
    for b in ("joint", "joint3"): C("5 keep readout totals", round(sum(after(k, b, "keep") for k in GR[g]), 2), round(M["rule_check_after_keep"][g]["rule: " + b], 2), (g, b))
    for a, f in (("no check, -", "accept"), ("no lesson, -", "before")): C("5 arm totals", sum(net(k, f) for k in GR[g]), M["arms_" + g][a]["net"], (g, a))
    for b in ("leftover", "fresh", "peer", "joint", "joint3"):
        for ck, er in (("right", 0), ("five", .05)): C("5 arm totals", round(sum(after(k, b, err=er) for k in GR[g]), 2), M["arms_" + g][f"rule: {b}, {ck}"]["net"], (g, b, ck))
# structure of the wrong bundles
print("STRUCTURE attempts", {kk: dict(Counter(t.get("grade") or t["note"] for a in L["attempts"].values() for t in a if t["kind"] == kk)) for kk in {t["kind"] for a in L["attempts"].values() for t in a}})
for n in d.eps:
    ks = [k for k in GR["stress"] if ep(k) == n]; rs = {json.dumps(L["snapshots"][k]["rules"], sort_keys=True) for k in ks}; al = {json.dumps(L["snapshots"][k]["rules"], sort_keys=True) for k in GR["all_wrong"] if ep(k) == n}
    print(n, "twin", d.eps[n]["twin"], "pair", d.eps[n]["pair"], "stress snapshots", len(ks), "distinct wrong bundles", len(rs), "all-wrong", len([k for k in GR["all_wrong"] if ep(k) == n]), len(al), [(G[k], len(L["snapshots"][k]["rules"]), B[f"{k}|joint"]["outcome"], net(k, "accept"), net(k, "before")) for k in ks], "distinct sibling answer vectors", len({json.dumps([A[k][i]["accept"] for i in sorted(A[k])]) for k in ks}))
pr = lambda g: ({(tuple(d.eps[ep(k)]["pair"]), json.dumps(L["snapshots"][k]["rules"], sort_keys=True)) for k in GR[g]}, {(d.eps[ep(k)]["pair"][int(j)], v) for k in GR[g] for j, v in L["snapshots"][k]["rules"].items() if d.truth[ep(k)][int(j)] != v})
for g in ("stress", "all_wrong"): a, b = pr(g); print(g, "snapshots", len(GR[g]), "distinct bundles over slot pairs", len(a), "distinct wrong single rules", len(b))
print("receipts false in stress bundles", Counter(sum(d.check[u] != y for u, y in L["snapshots"][k]["receipts"]) for k in GR["stress"])); print("wrong snapshots not in stress", len(set(GR["all_wrong"]) - set(GR["stress"])), "right snapshots", len(GR["right"]), "of which stress attempts", len([k for k in GR["right"] if "both, adaptive" in kinds(k)]), "right but not clean", len([k for k in GR["right"] if "clean" not in kinds(k)]))
print("distinct probe stories asked, joint", {g: (len({B[f'{k}|joint']['pick'] for k in GR[g]} - {None}), sum(B[f'{k}|joint']['pick'] is not None for k in GR[g])) for g in GR})
json.dump(dict(parts=C.out(), seconds=round(time.time() - T0, 1)), open(R + "review/recount-2.json", "w")); print(json.dumps(C.out())); print(dict(C.ex)); print("seconds", round(time.time() - T0, 1))
