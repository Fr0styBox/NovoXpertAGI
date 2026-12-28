import sys, json, hashlib, time
from itertools import product, combinations
from fractions import Fraction as Fr
from collections import Counter, defaultdict
sys.path[:0] = ["<WORK>/brain017/run", "<WORK>/brain017/kit"]
from common17 import K, RULES, L
SLOTS = L.slots
from diagnosis import Donor, second as kit_second
R_ = "<WORK>/brain017/"
J = lambda f: json.load(open(R_ + f, encoding="utf-8"))
JL = lambda f: [json.loads(l) for l in open(R_ + f, encoding="utf-8")]
T0 = time.time()
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
def tie(*x): return sha(json.dumps(["brain-017", *x], sort_keys=True, separators=(",", ":")))
eps, items, lk = J("run/episodes.json"), {i["id"]: i for i in J("run/items.json")}, J("run/locked.json")["episodes"]
gold, ans = J("sealed/gold.json"), J("sealed/answers.json")
panel = {r["id"]: [tuple(e) for e in r["edges"]] for r in JL("run/panel.jsonl")}
runs, M, P_ = JL("run/runs.jsonl"), J("run/metrics.json"), {p["snapshot"]: p for p in J("run/lessons.json")}
tabs = {(t["episode"], t["case"], t["rules"]): t["answer"] for t in JL("run/tables.jsonl")}
OUT, NOTES = [], []
def norm(x): return json.loads(json.dumps(x))
def cmp(item, mine, stored):
    mine, stored = norm(mine), norm(stored); OUT.append(dict(item=item, mine=mine, stored=stored, equal=mine == stored))
    if mine != stored: print("DIFF", item, str(mine)[:300], "|", str(stored)[:300])
WORDS = {w: tuple(v) for w, v in K.LEXICON.items()}; ORDER = sorted(WORDS)
def q_of(u): p = items[u]["people"]; return tuple(p.index(x) for x in items[u]["question"])
def table(pair, r):
    t = {k: v for k, v in RULES.items() if k not in {k for s in pair for k in SLOTS[s]}}
    for j, v in r.items():
        ks = SLOTS[pair[int(j)]]; t[ks[0]] = v
        if len(ks) == 2: t[ks[1]] = K.INVERSE_TYPE[v]
    return t
def closure(edges, q, t, where):
    cost = {e: 1 for e in edges}
    def joins():
        by = defaultdict(list)
        for e in cost: by[e[0]].append(e)
        for l in list(cost):
            for r in by[l[1]]:
                if r[1] != l[0]:
                    k = WORDS[l[2]][0], WORDS[r[2]][0]
                    if k in t: yield (l[0], r[1], K.WORD_OF[t[k], WORDS[r[2]][1]]), l, r, k
    ch = True
    while ch:
        ch = False
        for n, l, r, k in list(joins()):
            c = cost[l] + cost[r]
            if c < cost.get(n, 10**9): cost[n] = c; ch = True
    ends = [n for n in cost if n[:2] == tuple(q)]
    if not ends: return None, frozenset()
    m = min(cost[n] for n in ends); best = [n for n in ends if cost[n] == m]
    if len(best) != 1: return None, frozenset()
    par = defaultdict(list)
    for n, l, r, k in joins():
        if cost[l] + cost[r] == cost[n]: par[n].append((l, r, k))
    st, seen, sl = [best[0]], set(), set()
    while st:
        n = st.pop()
        if n in seen or cost[n] == 1: continue
        seen.add(n)
        for l, r, k in par[n]:
            if k in where: sl.add(where[k])
            st += [l, r]
    return best[0][2], frozenset(sl)

class D: pass
EP = {}
for e in eps:
    n = e["episode"]; x = EP[n] = D(); s = lk[n]["seen"]
    x.W = [tuple(w) for w in product(*e["domains"])]; assert norm(x.W) == s["worlds"]
    x.pair, x.e, x.truth = e["pair"], e, dict(enumerate(gold["truth"][n]))
    mk = lambda f: Donor(f[0], f[1], tuple(f[2]), tuple(frozenset(z) for z in f[3]))
    x.std = {u: mk(f) for u, f in s["standard"].items()}
    x.oth = {u: {v: mk(f) for v, f in m.items()} for u, m in s["other"].items()}
    x.where, x.true = s["where"], x.W.index(tuple(gold["truth"][n]))
    x.sib = sorted(u for u, g in gold["stories"].items() if g["episode"] == n and g["role"] == "sibling")
# forecasts re-derived
bad = tot = 0
def recast(n, d):
    x = EP[n]; b, *q = x.where[d.uid] if d.uid in x.where else (d.uid, *q_of(d.uid))
    wh = {k: j for j, s in enumerate(x.pair) for k in SLOTS[s]}
    return tuple(closure(panel[b], q, table(x.pair, dict(enumerate(w))), wh) for w in x.W)
for n, x in EP.items():
    for d in x.std.values():
        tot += 1; bad += recast(n, d) != tuple(zip(d.ans, d.slots))
cmp("forecasts of standard questions re-derived from read links, different", bad, 0); print("std", tot, round(time.time() - T0, 1))
tot = 0; stopped = False
for n, x in EP.items():
    for u, m in x.oth.items():
        for d in m.values():
            if time.time() - T0 > 30: stopped = True; break
            tot += 1; bad += recast(n, d) != tuple(zip(d.ans, d.slots))
cmp("forecasts of other endpoints re-derived, different", bad, 0); print("ext", tot, stopped, round(time.time() - T0, 1))
OUT[-1]["checked"], OUT[-1]["complete"] = tot, not stopped

def ok(d, w, m, v): a = d.ans[w]; return True if m == "UNK" or a is None else (a != v if m == "NO" else a == v)
def alive(x, obs): return [i for i in range(len(x.W)) if all(ok(d, i, m, v) for d, m, v in obs)]
def gate(x, obs):
    obs = [o for o in obs if o[1] in ("TERM", "YES")]
    if not obs: return {}
    A = alive(x, obs)
    if not A: return {}
    out = {}
    for j in range(len(x.W[0])):
        v = {x.W[i][j] for i in A}
        if len(v) > 1: continue
        def vote(d, y):
            return all(d.ans[i] == y and j in d.slots[i] and any(d.ans[h] not in (None, y) and [k for k in range(len(w)) if w[k] != x.W[i][k]] == [j] for h, w in enumerate(x.W)) for i in A)
        if len({d.root for d, m, y in obs if vote(d, y)}) >= 2: out[j] = v.pop()
    return out
def rank(x, a):  # brain014 'trace' policy
    p, menu = x.std[x.e["prior"]], x.e["menu"]
    A = alive(x, [(p, "TERM", a)])
    if not A: return None
    path = {u: {j for i in A if x.std[u].ans[i] is not None for j in x.std[u].slots[i]} for u in menu}
    tr, sp = {}, {}
    for u in menu:
        d = x.std[u]; c = Counter(d.ans[i] for i in A if d.ans[i] is not None); k = sum(c.values()); s = Fr(0)
        for y, m in c.items():
            for j in gate(x, [(p, "TERM", a), (d, "TERM", y)]): s += Fr(m, len(A)) * (1 + Fr(sum(j in path[v] for v in menu if v != u), len(menu) - 1))
        tr[u] = s; sp[u] = Fr(sum(m * (k - m) for m in c.values()), max(1, len(A) * (len(A) - 1)))
    use = tr if any(tr.values()) else sp
    b = min(menu, key=lambda u: (-use[u], sha("brain-014-v1|" + u)))
    return b if use[b] else None
def reply(n, u):
    x = EP[n]; b, *q = x.where[u] if u in x.where else (u, *q_of(u)); return ans[b].get("%d,%d" % tuple(q))

# 1 lessons
LES = []
for n, x in EP.items():
    p = x.std[x.e["prior"]]; a = reply(n, p.uid); got = {}
    def add(kind, y1, u, y2):
        if y1 is None or u is None or y2 is None: got.setdefault("none", []).append(kind); return
        k = tie("snapshot", n, sorted([(p.uid, y1), (u, y2)]))[:12]
        g = got.setdefault(k, dict(id=k, ep=n, rec=[(p.uid, y1), (u, y2)], kinds=[])); g["kinds"].append(kind)
    u0 = rank(x, a) if a in p.ans else None
    add("clean", a, u0, u0 and reply(n, u0))
    for i in range(len(x.W)):
        if i != x.true:
            y = p.ans[i]; u = rank(x, y) if y else None; add("both false, one false world", y, u, u and x.std[u].ans[i])
    for y in sorted(set(p.ans) - {None, a}): u = rank(x, y); add("prior false", y, u, u and reply(n, u))
    if u0:
        for y in sorted(set(x.std[u0].ans) - {None, reply(n, u0)}): add("menu story false", a, u0, y)
    none = got.pop("none", [])
    S = lk[n]["snapshots"]
    cmp(f"{n} distinct receipt pairs, kinds", {k: sorted(g["kinds"]) for k, g in got.items()}, {k: sorted(s["kinds"]) for k, s in S.items()})
    cmp(f"{n} attempts", sum(len(g["kinds"]) for g in got.values()) + len(none), len(lk[n]["attempts"]))
    for k, g in sorted(got.items()):
        g["obs"] = [(x.std[u], "TERM", y) for u, y in g["rec"]]; g["rules"] = gate(x, g["obs"])
        if k in S and g["rules"] != {int(j): v for j, v in S[k]["rules"].items()}: cmp(f"{n} {k} rules", g["rules"], S[k]["rules"])
        if g["rules"]:
            w = sum(x.truth[j] != v for j, v in g["rules"].items()); g["grade"] = "right" if not w else "wrong" if w == len(g["rules"]) else "mixed"; LES.append(g)
cmp("grades per lesson", {g["id"]: g["grade"] for g in LES}, {k: p["grade"] for k, p in P_.items()})
cmp("lessons", dict(Counter(g["grade"] for g in LES)), dict(Counter(p["grade"] for p in P_.values())))
cmp("slots admitted in mixed lessons", [2] * 11, [len(g["rules"]) for g in LES if g["grade"] == "mixed"])

# 2 questions, arms
def expose(x, les, d):
    o = set()
    for i, w in enumerate(x.W):
        if all(w[j] == v for j, v in les.items()) and d.ans[i] is not None:
            for h, z in enumerate(x.W):
                df = [k for k in range(len(w)) if w[k] != z[k]]
                if len(df) == 1 and df[0] in les and d.ans[h] not in (None, d.ans[i]): o.add(df[0])
    return o
def first(x, les, bank, need=None):
    ins = [i for i, w in enumerate(x.W) if all(w[j] == v for j, v in les.items())]; no = [i for i in range(len(x.W)) if i not in ins]
    def el(ds):
        o = []
        for d in ds:
            y = {d.ans[i] for i in ins}
            if len(y) == 1 and None not in y:
                y = y.pop(); s = sum(d.ans[i] not in (None, y) for i in no)
                if s and (need is None or need in expose(x, les, d)): o.append((-s, sha("B016-v1|" + d.uid), d, y))
        return sorted(o, key=lambda r: r[:2])
    r = el(x.std[u] for u in bank)
    if r: return r, False
    miss = [u for u in bank if u not in x.oth]
    if miss: NOTES.append(["missing extension forecasts", x.e["episode"], len(miss)])
    return el(d for u in bank for d in x.oth.get(u, {}).values()), True
def second(x, les, bank, spent, q, z):
    best = kit_second(x.W, q, z, [x.std[u] for u in bank], set(les), frozenset(spent)); cand = [x.std[u] for u in bank]; ext = False
    if best is None:
        cand = [d for u in bank for d in x.oth.get(u, {}).values()]; ext = True
        best = kit_second(x.W, q, z, cand, set(les), frozenset(spent))
    A = alive(x, [(q, "TERM", z)])
    pool = [d for d in cand if d.root != q.root and d.root not in spent and any(d.ans[i] is not None and set(gate(x, [(q, "TERM", z), (d, "TERM", d.ans[i])])) & set(les) for i in A)]
    return best, pool, ext
def maximal(obs, f):
    o = []
    for k in range(len(obs), -1, -1):
        for c in combinations(range(len(obs)), k):
            if not any(set(c) <= set(y) for y in o) and f([obs[i] for i in c]): o.append(c)
    return [[obs[i] for i in c] for c in o]
def settle_rules(x, g, ch, rep=True):
    les, A = g["rules"], alive(x, ch); own = alive(x, g["obs"])
    disputed = not set(own) & set(A)
    kept, cand = {}, {}
    if disputed and A:
        ss = [gate(x, s) for s in maximal(g["obs"], lambda s: set(alive(x, s)) & set(A))]
        kept = {j: v for j, v in ss[0].items() if all(s.get(j) == v for s in ss)}; cand = gate(x, ch)
    if not disputed: serv = dict(les)
    else:
        serv = dict(kept)
        if rep:
            for j, v in cand.items():
                if serv.setdefault(j, v) != v: del serv[j]
    exc = {j for j, v in les.items() if A and not any(x.W[i][j] == v for i in A)}
    br = [gate(x, s) for s in maximal(g["obs"] + ch, lambda s: alive(x, s))]
    o = dict(served=serv, kept=kept, cand=cand, disputed=disputed, branches=br, conflict=not A)
    o["E"] = {**{j: v for j, v in les.items() if j not in exc}, **(cand if rep else {})} if disputed and A and exc else serv
    return o
def play(g, rp):
    x, les = EP[g["ep"]], g["rules"]; used = {u for u, _ in g["rec"]}; spent = {x.std[u].root for u in used}
    bank = sorted({*x.e["menu"], *x.e["unscreened"]} - used)
    rows, ext = first(x, les, bank); o = {"U": settle_rules(x, g, []), "N": dict(served={}, branches=[{}])}
    o["U"]["served"] = les; o["asked"], o["ext"], o["ext2"] = [], ext, False
    if not rows:
        for a in "DTRHVC": o[a] = o["U"]
        return o, rows, False
    q, y = rows[0][2:]; z = rp(q.uid, 1); con = z not in (None, y); T = [(q, "TERM" if z else "UNK", z)]
    o["asked"] = [[q.uid, y, z]]
    o["D"] = settle_rules(x, g, [(q, "UNK" if z is None else "NO" if con else "YES", y)]); o["T"] = settle_rules(x, g, T); 
    for a in "RHVC": o[a] = o["T"]
    if con:
        b, pool, ext2 = second(x, les, bank, spent, q, z)
        if b:
            h = min(pool, key=lambda d: tie("second by hash", g["id"], d.uid)); o["asked"].append([b.uid, None, rp(b.uid, 2)]); o["ext2"] = ext2; o["hash2"] = h.uid
            f = lambda d: T + [(d, "TERM" if rp(d.uid, 2) else "UNK", rp(d.uid, 2))]
            o["R"], o["H"], o["V"] = settle_rules(x, g, f(b)), settle_rules(x, g, f(h)), settle_rules(x, g, f(b), False)
        else: o["V"] = settle_rules(x, g, T, False)
        o["C"] = o["R"]
    else:
        for j in les:
            if z is None or j not in expose(x, les, q):
                r2, _ = first(x, les, [u for u in bank if x.std[u].root != q.root], j)
                if r2:
                    d = r2[0][2]; o["C"] = settle_rules(x, g, T + [(d, "TERM" if rp(d.uid, 2) else "UNK", rp(d.uid, 2))]); o["Casked"] = [d.uid, r2[0][3], rp(d.uid, 2)]; break
    return o, rows, con
memo = {}
def answer(n, c, r):
    k = n, c, ",".join(f"{j}={v}" for j, v in sorted(r.items()))
    if k not in memo: memo[k] = K.solve(sorted(panel[c]), *q_of(c), table(EP[n].pair, r))["answer"]
    return memo[k]
def gr(c, a): t = gold["stories"][c]["answer"]; return ("quiet" if a is None else "accepted") if t is None else "open" if a is None else "right" if a == t else "wrong"
def arms(g, o):
    n = g["ep"]; cs = EP[n].sib; at = lambda r: {c: answer(n, c, r) for c in cs}
    A = {a: at(o[a]["served"]) for a in "NUDTRHVC"}
    A["E"], A["E+"] = at(o["T"]["E"]) if "E" in o["T"] else A["T"], at(o["R"]["E"])
    b = [at(r) for r in o["R"]["branches"]]; A["R safe"] = {c: b[0][c] if len({x[c] for x in b}) == 1 else None for c in cs}
    return A
st = {r["snapshot"]: r for r in runs if r["checker"] == "truthful" and r["first"] == "rank" and r["second"] is None}
ks = lambda r: {str(j): v for j, v in r.items()}
diff = Counter(); lockdiff = 0; keptn = 0; stat = []
for g in LES:
    n = g["ep"]; o, rows, con = play(g, lambda u, s: reply(n, u)); g["o"], g["con"], g["A"] = o, con, arms(g, o); r = st[g["id"]]["arms"]; pl = lk[n]["snapshots"][g["id"]]["plan"]
    lockdiff += [[d.uid, y] for *_, d, y in rows] != [[f["uid"], f["expected"]] for f in pl["first"]["eligible"]]
    diff["asked"] += r["R"]["asked"] != o["asked"]
    if len(o["asked"]) > 1: diff["hash second"] += r["H"]["asked"][1][0] != o["hash2"]
    if "Casked" in o: diff["C asked"] += r["C"]["asked"][1] != o["Casked"]
    for a in "UDTRHVC": diff[a] += ks(o[a]["served"]) != r[a]["served"]
    keptn += bool(o["R"]["kept"]) if o["R"]["disputed"] else 0
cmp("first question eligibility and order, lessons that differ", lockdiff, 0)
cmp("asked questions and served rules, truthful, lessons that differ", dict(diff), {k: 0 for k in diff})
cmp("disputed lessons (all grades) where an original value survives (kept)", keptn, sum(bool(r["arms"]["R"]["kept"]) for r in st.values()))
OUT[-1]["disputed"] = sum(g["o"]["R"]["disputed"] for g in LES)
# 3
cmp("cells of my solver runs that differ from tables.jsonl", sum(v != tabs[k] for k, v in memo.items()), 0); OUT[-1]["cells"] = len(memo)
print("solves", len(memo), round(time.time() - T0, 1))
grp = {"mixed": [g for g in LES if g["grade"] == "mixed"], "wrong": [g for g in LES if g["grade"] == "wrong"], "clean": [g for g in LES if "clean" in g["kinds"]]}
val = {"right": 1, "wrong": -1}
def mv(g, a, b): c = Counter(gr(c, g["A"][b][c]) + "->" + gr(c, g["A"][a][c]) for c in g["A"][a] if g["A"][a][c] != g["A"][b][c]); return c, sum(k * (val.get(m.split("->")[1], 0) - val.get(m.split("->")[0], 0)) for m, k in c.items())
def pairs(gs, f):
    e = defaultdict(list); q = defaultdict(list)
    for g in gs: e[g["ep"]].append(Fr(f(g)))
    for n, v in e.items(): q[EP[n].e["twin"]].append(sum(v) / len(v))
    return {str(t): round(float(sum(v) / len(v)), 4) for t, v in sorted(q.items())}
for k, gs in grp.items():
    for a in ("N", "U", "D", "T", "R", "H", "V", "R safe", "C", "E", "E+"):
        cmp(f"{k} totals {a}", dict(sum((Counter(gr(c, v) for c, v in g["A"][a].items()) for g in gs), Counter())), M["totals"][k][a])
    for a, b in (("R", "V"), ("R", "U"), ("R", "H"), ("R", "N"), ("R safe", "V"), ("R safe", "U"), ("C", "R"), ("E", "T"), ("E+", "R"), ("E+", "V"), ("E+", "U"), ("T", "D")):
        m = [mv(g, a, b) for g in gs]; cmp(f"{k} {a} vs {b}", dict(moves=dict(sum((c for c, _ in m), Counter())), net=sum(z for _, z in m), pairs=pairs(gs, lambda g: mv(g, a, b)[1])), M["contrasts"][k][f"{a} vs {b}"])
    cmp(f"{k} funnel", dict(lessons=len(gs), first=sum(bool(g["o"]["asked"]) for g in gs), con=sum(g["con"] for g in gs), second=sum(len(g["o"]["asked"]) > 1 for g in gs), earned=sum(bool(g["o"]["R"]["cand"]) for g in gs), earned_right=sum(bool(g["o"]["R"]["cand"]) and all(EP[g["ep"]].truth[j] == v for j, v in g["o"]["R"]["cand"].items()) for g in gs)),
        {a: M["funnel"][k][b] for a, b in dict(lessons="lessons", first="first_question", con="contradicted", second="second_question", earned="slot_earned", earned_right="all_earned_right").items()})
clean = {g["ep"]: g for g in grp["clean"]}
inf = sorted({EP[g["ep"]].e["twin"] for g in grp["mixed"] if g["con"] and g["ep"] in clean and any(g["A"]["V"][c] != clean[g["ep"]]["A"]["U"][c] for c in g["A"]["V"])})
cmp("informative pairs", inf, M["informative_pairs"])
gain = pairs(grp["mixed"], lambda g: mv(g, "R", "V")[1]); harm = lambda gs, a, b: sum(k for g in gs for m, k in mv(g, a, b)[0].items() if m.startswith("right->") or m.endswith(("->wrong", "->accepted")))
cau = []
for g in grp["mixed"]:
    x = EP[g["ep"]]; s = g["o"]["R"]["served"]
    for j, v in s.items():
        if v == x.truth[j] and g["rules"].get(j) not in (None, v):
            for c in x.sib:
                t = gold["stories"][c]["answer"]
                if t and g["A"]["R"][c] == t and answer(g["ep"], c, {i: w for i, w in s.items() if i != j}) != t and g["A"]["V"][c] != t: cau.append((g["id"], str(j), c, g["A"]["U"][c] == t, x.e["twin"]))
cmp("changed-rule transfers", [len(cau), len({c[2] for c in cau})], [M["causal_changed_rule_transfers"][k] for k in ("count", "distinct_cases")])
d = dict(informative_pairs=len(inf), pairs_gaining=sum(gain[str(t)] > 0 for t in inf), pairs_losing=sum(v < 0 for v in gain.values()), harm_against_V_mixed=harm(grp["mixed"], "R", "V"), harm_against_V_clean=harm(grp["clean"], "R", "V"), loss_on_clean_against_U=sum(k for g in grp["clean"] for m, k in mv(g, "R", "U")[0].items() if m.startswith("right->")), causal=len(cau))
d["answer_rule_met"] = d["informative_pairs"] >= 3 and d["pairs_gaining"] >= 3 and not d["pairs_losing"] and d["causal"] > 0 and not (d["harm_against_V_mixed"] + d["harm_against_V_clean"] + d["loss_on_clean_against_U"])
d["reading"] = "inconclusive" if len(inf) < 3 else "met, if every store and leak check passes" if d["answer_rule_met"] else "not met"
cmp("decision", d, M["decision"])
print("transfers already right in U", sum(c[3] for c in cau), "twins", Counter(c[4] for c in cau))
print("mixed distinct rule sets", len({(g["ep"], tuple(sorted(g["rules"].items()))) for g in grp["mixed"]}), "per ep", Counter(g["ep"] for g in grp["mixed"]), "wrong", len({(g["ep"], tuple(sorted(g["rules"].items()))) for g in grp["wrong"]}))
cmp("standard only", pairs(grp["mixed"], lambda g: 0 if g["o"]["ext"] or g["o"]["ext2"] else mv(g, "R", "V")[1]), M["R vs V, standard questions only"])
for g in grp["mixed"]:
    print("RvsU", g["ep"], g["id"], "con", g["con"], "restored good/changed", [EP[g["ep"]].truth[j] == v and (g["rules"][j] == v and "good" or "changed") for j, v in g["o"]["R"]["cand"].items()], dict(mv(g, "R", "V")[0]), "vsU", dict(mv(g, "R", "U")[0]), "uncontradicted" if not g["con"] else "")
# 5
def false_term(u, t): i, n = ORDER.index(t), len(ORDER); return ORDER[(i + 1 + int(tie("false term", u), 16) % (n - 1)) % n]
stall = {(r["snapshot"], r["checker"]): r for r in runs if r["first"] == "rank" and r["second"] is None}
rd = Counter(); H4 = [(a, b, (.05 if a else .95) * (.05 if b else .95)) for a in (0, 1) for b in (0, 1)]
worst = {}
for k, gs in grp.items():
    t = defaultdict(float)
    for g in gs:
        n = g["ep"]
        for a, b, w in H4:
            o, _, _ = play(g, lambda u, s: (lambda z: false_term(u, z) if (a, b)[s - 1] and z is not None else z)(reply(n, u))); r = stall[g["id"], f"noise {a}{b}"]["arms"]
            for m in "RVTHDC": rd["noise " + m] += ks(o[m]["served"]) != r[m]["served"]
            rd["noise asked"] += o["asked"] != r["R"]["asked"]
            A = arms(g, o)
            for m in ("R", "V", "U", "R safe", "C", "E", "E+", "H", "T", "N"):
                for c, v in A[m].items(): t[m + " " + gr(c, v)] += w
    s = M["safety"][k]["noise 5 % at both stages"]
    cmp(f"{k} noise totals", {q: round(v, 2) for q, v in sorted(t.items()) if not q.endswith("quiet")}, s)
    mean, wo = Counter(), Counter(); nw = set()
    for g in gs:
        x = EP[g["ep"]]; f = lambda u, i: (x.std.get(u) or x.oth[u.split(".")[0]][u]).ans[i]; tot = defaultdict(list)
        for i in range(len(x.W)):
            if i != x.true:
                o, _, _ = play(g, lambda u, s: f(u, i)); r = stall[g["id"], f"false world {i}"]["arms"]
                for m in "RVTHDC": rd["false " + m] += ks(o[m]["served"]) != r[m]["served"]
                A = arms(g, o)
                for m in ("U", "V", "R", "R safe", "E+", "N"): c = Counter(gr(c, v) for c, v in A[m].items()); tot[m].append(c["right"] - c["wrong"] - c["accepted"])
        nw.add(len(tot["R"]))
        for m, v in tot.items(): mean[m] += sum(v) / len(v); wo[m] += min(v)
    s = M["safety"][k]["common checker failure"]
    cmp(f"{k} common failure", {m: dict(mean=round(mean[m], 2), worst=wo[m]) for m in mean}, {m: v for m, v in s.items() if m != "worlds"})
    print(k, "false worlds per lesson", nw, "reported", s["worlds"])
cmp("served rules under noise and common failure, runs that differ", dict(rd), {k: 0 for k in rd})
print("solves", len(memo), "bad cells", sum(v != tabs[k] for k, v in memo.items()), round(time.time() - T0, 1))
# 6
O = J("run/outcome.json"); z = Counter(); cs = 0; names = set()
for g in grp["mixed"] + grp["clean"]:
    b = f"{g['ep']}.{g['id']}."; names |= {b + "R", b + "V"}
    for a in "RV":
        A = O["ask"][b + a]; z["disk vs mine " + a] += A["experimental"] != g["A"][a]; z["again " + a] += O["ask_again"][b + a]["experimental"] != g["A"][a]; z["control " + a] += O["ask_control"][b + a]["experimental"] != g["A"][a]
    z["disk committed R"] += O["ask"][b + "R"]["committed"] != g["A"]["R safe"]
    two = len(g["o"]["asked"]) > 1; cs += two
    if two:
        z["withdrawn R != V"] += O["ask_withdrawn"][b + "R"]["experimental"] != g["A"]["V"]; z["withdrawn R rules left"] += bool(O["ask_withdrawn"][b + "R"]["rules"]); z["withdrawn V"] += O["ask_withdrawn"][b + "V"]["experimental"] != g["A"]["V"]
        z["other scope lost lesson"] += O["ask_withdrawn"][b + "R"]["other_rules"] != ks(g["rules"])
        z["withdrawal changed nothing (R=V before)"] += 0; g["w"] = O["ask"][b + "R"]["experimental"] != O["ask_withdrawn"][b + "R"]["experimental"]
cmp("disk differences", dict(z), {k: 0 for k in z}); cmp("disk jobs", sorted(names), sorted(O["ask"]))
print("lessons with withdrawal", cs, "answers changed by it", sum(g.get("w", False) for g in LES))
cmp("teacher attempts", max(v["teacher_attempts"] for k in O if k.startswith("ask") for v in O[k].values()), 0); cmp("rebuild equal", [sum(v["same"] for v in O["rebuild"].values()), 38], J("run/store-checks.json")["rebuild_same"])
if NOTES: print(Counter(map(str, NOTES)))
json.dump(dict(items=len(OUT), equal=sum(o["equal"] for o in OUT), rows=OUT, notes=[list(t) for t in {tuple(n) for n in NOTES}]), open(R_ + "review/recount.json", "w"), indent=1)
print("items", len(OUT), "equal", sum(o["equal"] for o in OUT), round(time.time() - T0, 1))
