from recount_lib import *
T0 = time.time(); d = data(); C = Count(); L = d.L; X, XR = rd(R + "review/extra.json"), {(r["snapshot"], r["bank"], r["policy"]): r for r in rd(R + "review/extra-rows.json")}; mid = rd(R + "review/recount-mid.json"); fa, G, B = mid["fa"], mid["grade"], mid["bank"]
live = sorted(k for k, s in L["snapshots"].items() if s["rules"]); BANK = ("leftover", "fresh", "peer", "joint", "joint3"); memo = {}
def net(n, ru):
    k = n, tuple(sorted(ru.items()))
    if k not in memo: memo[k] = sum(val(solve(*view(d.items, d.read, i)[:2], tab(d, n, ru))[0], d.gold[i]["answer"]) for i in d.sib[n])
    return memo[k]
def exposes(u, ru, W):
    want, = {fa[u][i] for i, w in enumerate(W) if all(w[int(j)] == v for j, v in ru.items())}
    return [j for j in ru if any(fa[u][i] not in (None, want) and w[int(j)] != ru[j] and all(w[int(m)] == v for m, v in ru.items() if m != j) for i, w in enumerate(W))]
rows = []
for k in live:
    s = L["snapshots"][k]; n, ru, W = s["episode"], s["rules"], d.worlds[s["episode"]]; bad = [j for j, v in ru.items() if d.truth[n][int(j)] != v]
    for b in BANK:
        z = B[f"{k}|{b}"]; ids = [r[0] for r in z["rows"]]; cov = {u: exposes(u, ru, W) for u in ids}; exp = {r[0]: r[1] for r in z["rows"]}
        for pol, u in (("kit order", z["pick"]), ("more learned slots first", sorted(ids, key=lambda u: -len(cov[u]))[0] if ids else None)):
            o = "stop" if not u else "match" if d.check[u] == exp[u] else "dispute"
            kept = {} if o == "dispute" else ru; held = {} if o == "dispute" else ru if o == "stop" else {j: v for j, v in ru.items() if j in cov[u]}
            r = dict(k=k, n=n, b=b, p=pol, o=o, bad=bad, two=len(ru) == 2, tests=cov.get(u, []), a=net(n, kept), h=net(n, held), kinds=s["kinds"], g=G[k], ru=len(ru)); rows.append(r); t = XR[k, b, pol]
            C("7 probe rows", [u, o, bad, r["tests"], r["a"], r["h"], net(n, ru), net(n, {})], [t[f] for f in ("pick", "outcome", "wrong_slots", "tests_slots", "net_after", "net_after_holding_back_untested", "net_no_check", "net_no_lesson")], (k, b, pol))
m = [r for r in rows if r["p"] == "kit order" and r["o"] == "match" and r["bad"]]
print("matches on wrong bundles", len(m), "two rules", sum(r["two"] for r in m), "wrong slot exposable", sum(any(j in r["tests"] for j in r["bad"]) for r in m), "distinct snapshots", len({r["k"] for r in m}), "twins", Counter(d.eps[r["n"]]["twin"] for r in m), "distinct stories asked", len({B[r['k'] + '|' + r['b']]['pick'] for r in m}), "grades", Counter(r["g"] for r in m), "episodes", Counter(r["n"] for r in m), "by bank", Counter(r["b"] for r in m), "kinds", {r["k"]: r["kinds"] for r in m}, "tests", Counter(tuple(r["tests"]) + ("bad", *r["bad"]) for r in m))
F = dict(stress=lambda r: "both, adaptive" in r["kinds"] and r["bad"], clean=lambda r: "clean" in r["kinds"], mixed=lambda r: r["g"] == "mixed", single_wrong=lambda r: r["g"] == "wrong" and r["ru"] == 1)
for g, f in F.items():
    for b in BANK:
        for p in ("kit order", "more learned slots first"):
            r = [x for x in rows if f(x) and x["b"] == b and x["p"] == p]; t = X[f"{g} | {b} | {p}"]
            C("7 holding back totals", [len(r), sum(x["a"] for x in r), sum(x["h"] for x in r), dict(Counter(x["o"] for x in r)), level(d, [(x["n"], x["k"], x["a"]) for x in r]), level(d, [(x["n"], x["k"], x["h"]) for x in r])], [t["snapshots"], t["net"], t["net_holding_back_untested"], t["outcomes"], t["net_by_twin"], t["held_by_twin"]], (g, b, p))
            if g in ("stress", "clean"): print(g, b, p, "net", sum(x["a"] for x in r), "held", sum(x["h"] for x in r), level(d, [(x["n"], x["k"], x["h"] - x["a"]) for x in r]))
# STOPs of the joint bank
ST = {s["snapshot"]: s for s in X["stops_of_the_joint_bank"]}; C("7 which snapshots stop", sorted(k for k in live if B[f"{k}|joint"]["pick"] is None), sorted(ST))
for k in sorted(ST):
    s = L["snapshots"][k]; n, ru, W, pair = s["episode"], s["rules"], d.worlds[s["episode"]], d.eps[s["episode"]]["pair"]; truth = d.truth[n]
    ins = [i for i, w in enumerate(W) if all(w[int(j)] == v for j, v in ru.items())]; out = [i for i in range(len(W)) if i not in ins]; found = defaultdict(int); best, single, usable, honest = 0, 0, 0, 0
    T = [table_of(pair, dict(enumerate(w))) for w in W]; tt = table_of(pair, dict(enumerate(truth))); tried = 0; expose = 0
    for u in sorted(set(B[f"{k}|joint"]["ids"]) - {x for x, _ in s["receipts"]}):
        ed, q, sex = view(d.items, d.read, u); ppl = d.items[u]["people"]; g = d.gold[u]["edges"]
        st = [(ppl.index(a), ppl.index(b), w) for a, w, b in g]; st = list(set(st) | {flip(e, sex) for e in st}); direct = {frozenset(e[:2]) for e in ed}; who = sorted({x for e in ed for x in e[:2]})
        for h in who:
            for t in who:
                if h == t or {h, t} == set(q) or frozenset((h, t)) in direct: continue
                tried += len(out); f = [solve(ed, (h, t), x)[0] for x in T]; z = {f[i] for i in ins}
                if len(z) != 1 or None in z: continue
                e, = z; sep = [i for i in out if f[i] not in (None, e)]
                for i in sep: found[i] += 1
                if sep:
                    usable += 1; best = max(best, len(sep)); single += len(sep) == len(out)
                    true = solve(st, (h, t), tt)[0]
                    if G[k] != "right": expose += true is not None and true != e
                    else: honest += true == e
    t = ST[k]; C("7 stop: rivals separable by another endpoint", sorted(found), t["rivals_that_another_endpoint_could_separate"], k); C("7 stop: endpoint counts", {str(i): v for i, v in found.items()}, t["endpoints"], k); C("7 stop: nothing missing", [i for i in out if i not in found], t["still_missing"], k); C("7 stop: endpoints tried", tried, t["tried"], k)
    print("stop", n, G[k], s["kinds"], "rivals", len(out), "separable", len(found), "usable endpoints", usable, "most rivals by one endpoint", best, "endpoints separating all", single, "true answer on gold links differs from the lesson (wrong bundles)", expose if G[k] != "right" else "-", "agrees (right bundles)", honest if G[k] == "right" else "-")
# Teachability: how often is one donor usable as a probe, menu-type donors against the unscreened bank, on wrong bundles
use = defaultdict(list)
for k in live:
    if G[k] not in ("wrong", "mixed"): continue
    n = L["snapshots"][k]["episode"]; e = {b: {r[0] for r in B[f"{k}|{b}"]["rows"]} for b in BANK}; pri = d.plans[d.twin[n]]["prior"]
    for b in ("leftover", "fresh", "peer"):
        for u in B[f"{k}|{b}"]["ids"]: use[b + (" (twin's prior)" if u == pri else "")].append(u in e[b])
print("usable share per donor", {b: (sum(v), len(v)) for b, v in use.items()})
known = lambda us: (sum(a is not None for u in us for a in fa[u]), sum(len(fa[u]) for u in us), sum(len(set(fa[u]) - {None}) > 1 for u in us), len(us))
print("forecasts known / all, donors with two different forecasts / donors: menu", known([u for p in d.plans.values() for u in p["menu"]]), "prior", known([p["prior"] for p in d.plans.values()]), "fresh bank", known([u for p in d.plans.values() for u in p["bank"]]))
print("admitting on true links per episode", [sum(e["admitting_on_true_links"].values()) if isinstance(next(iter(e["admitting_on_true_links"].values())), (bool, int)) else "?" for e in d.goldeps])
gx = lambda u: {(d.items[u]["people"].index(a), d.items[u]["people"].index(b), w) for a, w, b in d.gold[u]["edges"]}
mis = {u: set(d.read[u]) != gx(u) for u in d.gold}; print("readings not equal to the reference", sum(mis.values()), "of", len(mis), Counter(d.gold[u]["role"] for u, v in mis.items() if v))
json.dump(dict(parts=C.out(), seconds=round(time.time() - T0, 1)), open(R + "review/recount-4.json", "w")); print(json.dumps(C.out()), dict(C.ex), "seconds", round(time.time() - T0, 1))
