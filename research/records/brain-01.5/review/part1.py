from base import *
t0 = time.perf_counter(); T = Tally()
plansf, out, statesf, decf = L(R+"plans.json"), L(R+"outcome.json"), L(R+"states.json"), L(R+"decisions.json")
P, jobs, eps = plansf["plans"], L(R+"jobs.json"), {e["episode"]: e for e in L(R+"episodes.json")}
G = L(S+"gold.json"); gs, tr = G["stories"], {e["episode"]: e for e in G["episodes"]}
items = {i["id"]: i for i in L(R+"items.json")}; panel = {(r:=json.loads(l))["id"]: r for l in open(R+"panel.jsonl", encoding="utf-8")}
print("rules", len(RULES), "official same", RULES == {k: v for k, v in kin.OFFICIAL_TYPE_RULES.items() if k in RULES}, "official", len(kin.OFFICIAL_TYPE_RULES), "slots", len(SL))
for n, d, x in (("plans", plansf["digest"], P), ("states", statesf["digest"], statesf["states"]), ("decisions", decf["digest"], decf["rows"])): T.eq("digest", dg(x), d, n)
T.eq("digest", out["plan_digest"], plansf["digest"], "outcome"); T.eq("digest", dg(out["gate"]), statesf["digest"], "gate")
ep = {i: g["episode"] for i, g in gs.items()}
q = lambda i: [items[i]["people"].index(x) for x in items[i]["question"]]
ed = lambda i: [tuple(e) for e in panel[i]["edges"]]
memo = {}
def A(i, table, *rest):
    k = i, tuple(sorted(table.items()))
    if k not in memo: memo[k] = ans(ed(i), q(i), table)
    return memo[k]
targets = {n: [i for i in gs if ep[i] == n and gs[i]["role"] not in ("prior", "menu")] for n in eps}
donors = {n: [i for i in gs if ep[i] == n and gs[i]["role"] in ("prior", "menu")] for n in eps}
checker, receipts = L(S+"checker.json"), L(S+"receipts.json")
for i, a in checker.items(): T.eq("receipt = reference", a, gs[i]["answer"])
for i, a in receipts.items(): T.eq("receipt = reference", a, checker[i])
FC, WD = {}, {}
for n, e in eps.items():
    WD[n] = list(product(*e["domains"]))
    for i in donors[n]:
        f = []
        for w in WD[n]:
            t = without(e["pair"])
            for j, v in enumerate(w): t = put(t, e["pair"][j], v)
            p = proof(ed(i), q(i), t); f.append((p[0], sorted(e["pair"].index(s) for s in p[5] if s in e["pair"])))
        FC[i] = f
        T.eq("forecasts", [list(x) for x in f], P[n]["forecasts"][i], i)
    T.eq("truth of rules", [RULES[SL[s][0]] for s in e["pair"]], list(tr[n]["truth"]))
def state(n, obs, strict=False, plain=False):
    ws = WD[n]; none = "#none"
    F = {u: [((a or none) if strict else a, s) for a, s in FC[u]] for u, _ in obs}
    live = [i for i in range(len(ws)) if all(F[u][i][0] in (None, a) for u, a in obs)]
    uniq, sup = {}, {}
    if live:
        for j in range(len(ws[0])):
            v = {ws[i][j] for i in live}
            if len(v) > 1: continue
            uniq[j] = v.pop(); sup[j] = 0
            for u, a in obs:
                good = True
                for i in live:
                    others = [k for k in range(len(ws)) if ws[k][j] != ws[i][j] and all(ws[k][x] == ws[i][x] for x in range(len(ws[0])) if x != j)]
                    good &= F[u][i][0] == a and (plain or j in F[u][i][1]) and any(F[u][k][0] not in (None, a) for k in others)
                sup[j] += good
    return dict(live=live, uniq=uniq, sup=sup, rules={j: uniq[j] for j in uniq if sup[j] >= 2}, one={j: uniq[j] for j in uniq if sup[j]})
def table(n, r):
    t = without(eps[n]["pair"])
    for j, v in r.items(): t = put(t, eps[n]["pair"][j], v)
    return t
def ask(n, r): t = table(n, r); return {i: A(i, t) for i in targets[n]}
name = lambda n, r: {"+".join(SL[eps[n]["pair"][j]][0]): v for j, v in r.items()}
def same(cat, got, rec, tag):
    T.eq(cat, set(got), set(rec), tag)
    for i in got: T.eq(cat, got[i][:2], (rec[i]["answer"], rec[i]["status"]), tag + i)
# branches: rules, answers in every state
COND = {}
info = {}
for b, job in jobs.items():
    n, x = b.split("."); rec = [tuple(r) for r in job["receipts"]]
    want = [P[n]["prior"]] + ([] if x == "none" else P[n]["menu"] if x == "all" else [P[n]["menu"][int(x[1])]])
    T.eq("receipts of the branch", rec, [(u, checker[u]) for u in want], b)
    st = state(n, rec); base = ask(n, {})
    for f in ("gate",): T.eq("rules from receipts", name(n, st["rules"]), out[f][b]["rules"], b)
    left = [r for r in rec if r[0] != job["withdraw"]]; sl = state(n, left)
    for f in ("gate_withdrawn", "gate_replayed"): T.eq("rules from receipts", name(n, sl["rules"]), out[f][b]["rules"], b+f)
    af = ask(n, st["rules"]); foreign = put(without(eps[n]["pair"]), eps[n]["pair"][0], job["foreign"][2]); fo = {i: A(i, foreign) for i in targets[n]}
    T.eq("foreign value differs", job["foreign"][2] != RULES[SL[eps[n]["pair"][0]][0]], True)
    wd = ask(n, sl["rules"])
    for f, a in (("ask", af), ("ask_removed", base), ("ask_restored", af), ("ask_withdrawn", wd)):
        same("answers", base, out[f][b]["before"], b+f+"before"); same("answers", a, out[f][b]["after"], b+f)
    same("answers", fo, out["ask"][b]["other_scope"], b+"other")
    if x == "all": continue
    for i in targets[n]:
        u, v = base[i][0], af[i][0]; d = decf["rows"][b][i]["decisions"]
        T.eq("decisions", dict(keep=u if u is not None else v, accept=v, defer=v if u is None or u == v else None), d, b+i)
        T.eq("decisions", (decf["rows"][b][i]["before"]["answer"], decf["rows"][b][i]["after"]["answer"]), (u, v))
    g = lambda z: {i: z[i][0] for i in z}
    B_, A_ = g(base), g(af)
    c = {"keep": {i: B_[i] if B_[i] is not None else A_[i] for i in B_}, "accept": A_, "defer": {i: A_[i] if B_[i] in (None, A_[i]) else None for i in B_}, "rules removed": B_, "restored": A_, "other scope": g(fo), "source withdrawn": g(wd), "gate U": g(ask(n, state(n, rec, strict=True)["rules"]))}
    if len(rec) > 1: c["cold"] = g(ask(n, state(n, rec[1:])["one"]))
    for k, v in c.items(): COND[n, x, k] = v
    pr = state(n, rec[:1])
    info[n, x] = {j: (v == RULES[SL[eps[n]["pair"][j]][0]], "confirmed only" if j in pr["uniq"] else "newly settled") for j, v in st["rules"].items()}
for n in eps: COND[n, "all rules known", "accept"] = {i: a[0] for i, a in ask(n, dict(enumerate(tr[n]["truth"]))).items()}
# selection
def choose(n, obs, policy, menu):
    s0, p0 = state(n, obs), state(n, obs, plain=True); live = s0["live"]
    if not live or len(s0["rules"]) == 2: return None, {}
    pick_r = lambda s: s["rules"] if obs else s["one"]
    paths = {u: {j for j in (0, 1) if j not in s0["rules"] and any(j in FC[u][i][1] and FC[u][i][0] is not None for i in live)} for u in menu}
    sc = {}
    for u in menu:
        cnt = Counter(FC[u][i][0] for i in live); cnt.pop(None, None); N = len(live); known = sum(cnt.values())
        v = dict(split=sum(a*(known-a) for a in cnt.values())/(N*(N-1)) if N > 1 else 0., trace=0., forecast=0.)
        for r, c in cnt.items():
            v["forecast"] += c/N*len(set(pick_r(state(n, [*obs, (u, r)], plain=True)))-set(pick_r(p0)))
            for j in set(pick_r(state(n, [*obs, (u, r)])))-set(pick_r(s0)): v["trace"] += c/N*(1+sum(j in paths[z] for z in menu if z != u)/max(1, len(menu)-1))
        sc[u] = v
    use = policy if any(v[policy] > 0 for v in sc.values()) else "split"
    h = lambda u: hashlib.sha256(("brain-014-v1|"+u).encode()).hexdigest()
    b = min(menu, key=lambda u: (-round(sc[u][use], 12), h(u)))
    return (b if sc[b][use] > 0 else None), {u: sc[u][use] for u in menu}
ties = {}
for n, p in P.items():
    ob = [(p["prior"], checker[p["prior"]])]
    for reg, o in (("warm", ob), ("cold", [])):
        for a in ("trace", "forecast", "split"):
            k, s = choose(n, o, a, p["menu"]); T.eq("selection", k, p[reg][a]["pick"], n+reg+a)
            if reg == "warm" and a == "split": m = max(s.values()); ties[n] = [p["menu"].index(u) for u in s if abs(s[u]-m) < 1e-9] if m > 0 else []
    T.eq("prior state", state(n, ob)["live"], p["prior_state"]["alive"], n)
for n, p in P.items():
    for a in ("trace", "forecast", "split"):
        for reg, cs in (("warm", ("keep","accept","defer","rules removed","restored","other scope","source withdrawn","gate U")), ("cold", ("cold",))):
            k = p[reg][a]["pick"]; s = f"q{p['menu'].index(k)}" if k else "none"
            for c in cs: COND[n, a, c] = COND.get((n, s, c)) or COND[n, "none", "accept"]
def count(n, z):
    c = Counter()
    for i in targets[n]:
        g, x, y = gs[i]["answer"], COND[n, "none", "accept"][i], z[i]
        if g is None: c["unsupported_new"] += x is None and y is not None; continue
        s = lambda a: "open" if a is None else "right" if a == g else "wrong"
        if s(x) != s(y): c[s(x)+"_to_"+s(y)] += 1
        c[s(y)+"_after"] += 1; c["clash"] += x is not None and y is not None and x != y
    c["net"] = c["open_to_right"]+c["wrong_to_right"]-c["right_to_wrong"]-c["right_to_open"]; c["new_wrong"] = c["open_to_wrong"]+c["right_to_wrong"]
    return c
M = L(R+"metrics.json"); CN = {k: count(k[0], z) for k, z in COND.items()}
def tot(a, c, F): return {f: sum(CN[n, a, c][f] for n in eps) for f in F}
for a, cs in M["arms"].items():
    for c, v in cs.items():
        w = tot(a, c, v)
        for f in v: T.eq("arm totals", w[f], v[f], a+c+f)
        if a != "forecast": print(a, c, {f: w[f] for f in ("net","new_wrong","right_after","wrong_after","open_after","clash","unsupported_new")})
for lab, a in (("none", "none"), ("ceiling", "all rules known")):
    for f, v in M[lab].items(): T.eq("arm totals", tot(a, "accept", [f])[f], v, lab+f)
for c, v in M["uniform"].items():
    for f in v: T.eq("arm totals", sum(CN[n, f"q{m}", c][f] for n in eps for m in range(4))/4, v[f], "uniform"+c+f)
net = lambda n, m: CN[n, f"q{m}", "accept"]["net"]
sp = dict(mean=sum(sum(net(n, m) for m in t)/len(t) for n, t in ties.items()), lowest=sum(min(net(n, m) for m in t) for n, t in ties.items()), highest=sum(max(net(n, m) for m in t) for n, t in ties.items()))
for k, v in sp.items(): T.eq("separation over ties", round(v, 9), round(M["split_over_ties"][k], 9), k)
T.eq("separation over ties", {n: len(t) for n, t in ties.items()}, M["split_over_ties"]["tied"]); print("split", sp)
T.eq("arm totals", sum(max(0, *(net(n, m) for m in range(4))) for n in eps), M["best_single_question"], "best single")
ks = Counter(); gain = Counter(); both = 0
for n, p in P.items():
    r = info[n, f"q{p['menu'].index(p['warm']['trace']['pick'])}"]; g = CN[n, "trace", "accept"]; g = g["open_to_right"]+g["wrong_to_right"]
    for ok, k in r.values(): ks[k+(", right" if ok else ", WRONG")] += 1
    kk = {k for _, k in r.values()}
    for k in kk: gain[k] += g
    both += g if len(kk) == 2 else 0
T.eq("rule kinds", dict(ks), M["trace_rules"]); T.eq("rule kinds", dict(gain), M["trace_gains_by_rule_kind"]); print("gains by kind", dict(gain), "in episodes with both kinds", both)
print("all stored rules right in q branches:", all(ok for v in info.values() for ok, _ in v.values()), sum(len(v) for v in info.values()))
SC = L(R+"scores.json")
for t in SC:
    w = CN[t["episode"], t["arm"], t["condition"]]
    for f in ("net","new_wrong","right_after","wrong_after","open_after","clash","open_to_right","wrong_to_right","open_to_wrong","right_to_wrong","right_to_open","wrong_to_open","unsupported_new"): T.eq("scores.json", w[f], t[f], str(t["episode"])+t["arm"]+t["condition"]+f)
nrow = 0; seen = set()
for l in open(R+"scores.jsonl"):
    r = json.loads(l); nrow += 1; n, i = r["episode"], r["case"]; k = (n, r["arm"], r["condition"])
    dup = (k, i) in seen; seen.add((k, i))
    T.eq("scores.jsonl", (r["before"], r["after"], r["reference"], r["role"], dup, r["target_teacher_attempts"]), (COND[n,"none","accept"][i], COND[k][i], gs[i]["answer"], gs[i]["role"], False, 0), str(k)+i)
print("rows", nrow, "episode sizes", {n: len(v) for n, v in targets.items()}, "supported", sum(gs[i]["answer"] is not None for v in targets.values() for i in v))
cl = [(n, i) for n in eps for i in targets[n] if COND[n,"none","accept"][i] not in (None, COND[n,"trace","accept"][i])]; print("trace clashes", len(cl))
r = Counter((set(ed(i)) == {(items[i]["people"].index(a), items[i]["people"].index(b), w) for a, w, b in gs[i]["edges"]}) for v in targets.values() for i in v); print("targets read exactly", r)
T.show(); json.dump(dict(n=T.n, bad=T.bad), open("<WORK>/brain015/review/p1.json", "w")); print("sec", round(time.perf_counter()-t0, 1))
