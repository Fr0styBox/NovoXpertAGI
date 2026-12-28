from base import *
import random, re
t0 = time.perf_counter(); T = Tally()
CJ, DET, MET = L(R+"clashes.json"), L(R+"clash-detail.json"), L(R+"clash-metrics.json")
T.eq("digest", dg(CJ["rows"]), CJ["digest"], "clashes")
it = {i["id"]: i for i in L(R+"natural/items.json")}; gd = L(S+"natural/gold.json"); pan = [json.loads(l) for l in open(R+"natural/panel.jsonl", encoding="utf-8")]
ch = {c["id"]: c for c in L(R+"challenge/cases.json")}; hd = L(S+"challenge/hidden.json")
PO = ("arbitrary","difference","alert_first","alert_only","look_ahead"); tl = lambda x: json.loads(json.dumps(x))
def build(E, q, sex, ot, nt):
    a, b = proof(E, q, ot), proof(E, q, nt); x, y = a[0], b[0]
    c = dict(old=x, new=y, old_status=a[1], new_status=b[1], clash=x is not None and y is not None and x != y)
    if not c["clash"]: return c
    can = lambda s: {canon(e, sex) for e in s}
    om, oy, nm, ny = can(a[4]), can(a[3]), can(b[4]), can(b[3]); have = set(E)
    allc = {z for z in can(E) if {z[0], z[1]} != set(q)}
    os_, ns = (om-ny) & allc, (nm-oy) & allc; pool = os_ | ns
    al = {z for z in allc if not (z in have and inv(z, sex) in have)}
    no = {}
    for z in allc:
        left = [e for e in E if e != z and e != inv(z, sex)]
        r = {ans(left, q, ot)[0], ans(left, q, nt)[0]} - {None}
        no[z] = r.pop() if len(r) == 1 and r <= {x, y} else None
    dec = {z for z in pool if no[z] is not None}
    c.update(old_cost=a[2], new_cost=b[2], old_side=sorted(os_), new_side=sorted(ns), alerts=sorted(al), no=sorted([z, v] for z, v in no.items()),
             menu={k: sorted(v) for k, v in dict(arbitrary=allc, difference=pool, alert_first=(pool & al) or pool, alert_only=pool & al, look_ahead=(dec & al) or dec).items()})
    return c
rows, INFO = {"natural": {}, "challenge": {}}, {}
read = Counter(); size = Counter()
for r in pan:
    i = r["id"]; p = it[i]["people"]; sex = [it[i]["genders"][x] for x in p]; q = tuple(p.index(x) for x in it[i]["question"]); E = sorted({tuple(e) for e in r["edges"]})
    facts = {(p.index(a), p.index(b), w) for a, w, b in gd[i]["edges"]}; g = gd[i]["answer"]; INFO[i] = E, q, sex, facts, g
    full = proof(E, q, RULES); read["stories"] += 1; read["exact"] += set(E) == facts; read["right"] += full[0] == g; read["wrong"] += full[0] not in (None, g)
    T.eq("reference answers from true links", ans(facts, q, RULES)[0], g, i)
    if full[0] is None: read["open"] += 1; continue
    for s in sorted(full[5]):
        t = without((s,))
        if ans(E, q, t)[0] != full[0]: rows["natural"][i, s] = build(E, q, sex, t, RULES)
print("reading", dict(read)); T.eq("reading", {k: read[k] for k in MET["natural"]["reading"]}, MET["natural"]["reading"])
for i, c in ch.items():
    E, q = sorted({tuple(e) for e in c["edges"]}), tuple(c["query"]); h = hd["cases"][i]; facts = {tuple(x) for x in h["facts"]}
    INFO[i] = E, q, c["genders"], facts, h["gold"]; t = without((c["slot"],)); nt = put(t, c["slot"], c["value"]); k = build(E, q, c["genders"], t, nt); rows["challenge"][i, c["slot"]] = k
    gr = lambda a: "open" if a is None else "right" if a == h["gold"] else "wrong"
    x, y = gr(k["old"]), gr(k["new"])
    cat = {("wrong","right"):"repair",("right","wrong"):"harm",("wrong","wrong"):"neither",("right","open"):"answer becomes open",("wrong","open"):"answer becomes open",("open","wrong"):"open becomes wrong"}.get((x, y))
    if (x, y) == ("open","right") and h["link"] and canon(h["link"], c["genders"]) not in {canon(z, c["genders"]) for z in proof(E, q, nt)[3]}: cat = "right beside an irrelevant fault"
    T.eq("challenge category", cat, h["category"], i)
    wr, wl = c["value"] != RULES[SL[c["slot"]][0]], set(E) != facts
    T.eq("challenge fault type", {(1,0):"wrong rule",(0,1):"wrong link",(1,1):"both"}.get((wr, wl)), h["fault"], i)
    T.eq("challenge reference", ans(facts, q, RULES)[0], h["gold"], i)
T.eq("cells", sorted(map(tuple, hd["cells"])), sorted((a, b, sum(h["category"] == a and h["fault"] == b for h in hd["cases"].values())) for a, b, _ in hd["cells"]))
det = {}
for S_ in rows:
    rec = {(r["id"], r["slot"]): r for r in CJ["rows"][S_]}; T.eq(S_+" rows: set", sorted(rec), sorted(rows[S_])); D = {(r["id"], r["slot"]): r for r in DET[S_]}
    for k, c in rows[S_].items():
        r = rec[k]
        for f in ("old","new","clash", *(() if c["clash"] else ("old_status","new_status"))): T.eq(S_+" rows", c[f], r[f], str(k)+f)
        if c["clash"]:
            for f in ("old_cost","new_cost","old_side","new_side","alerts"): T.eq(S_+" clashes", tl(c[f]), r[f], str(k)+f)
            T.eq(S_+" clashes", sorted(tl(c["no"])), sorted(r["no"]), str(k)+"no")
            for p in PO:
                T.eq(S_+" clashes", tl(c["menu"][p]), r["menu"][p], str(k)+p)
                nm = min(("|".join(map(str, z)) for z in c["menu"][p]), key=lambda u: dg(["brain015", k[0]+(str(k[1]) if S_ == "natural" else ""), u]), default=None); T.eq(S_+" hash choice", nm, r["picks"][p], str(k)+p)
def outcomes(k, c):
    E, q, sex, facts, g = INFO[k[0]]; gr = lambda a: "deferred" if a is None else "right" if a == g else "wrong"
    o = {}
    for p, a in (("keep", c["old"]), ("accept", c["new"]), ("defer", None)):
        for r in ("right","five","flipped"): o[p, r] = Counter({gr(a): 1.})
    for p in PO:
        m = c["menu"][p]
        for r, e in (("right", 0.), ("five", .05), ("flipped", 1.)):
            v = Counter()
            for z in m:
                tru = z in facts or inv(z, sex) in facts; pno = e if tru else 1-e
                v[gr(c["no"][z])] += pno/len(m); v["deferred"] += (1-pno)/len(m)
            if m: v["checks"] = 1.
            else: v["deferred"] = 1.
            o[p, r] = v
    return o
def full(o, p, r, back): return {s: o[p, r][s]+o[p, r]["deferred"]*o[back, "right"][s] for s in ("right","wrong")}
def net(o, p, r, back="keep"): f = full(o, p, r, back); return f["right"]-f["wrong"]
def boot(by, seed, n=20000, extra=0):
    v = list(by)+[0.]*extra; rng = random.Random(seed); s = sorted(sum(rng.choices(v, k=len(v))) for _ in range(n)); return round(s[int(.025*n)], 2), round(s[int(.975*n)], 2)
RES = {}
for S_, m in (("natural", MET["natural"]), ("challenge", MET["challenge"])):
    cs = {k: dict(c) for k, c in rows[S_].items() if c["clash"]}
    for c in cs.values(): c["no"] = {tuple(z): v for z, v in c["no"]}
    O = {k: outcomes(k, c) for k, c in cs.items()}; RES[S_] = cs, O
    kinds, sts = Counter(), defaultdict(set)
    for k, c in rows[S_].items():
        g = INFO[k[0]][4]; gr = lambda a: "open" if a is None else "right" if a == g else "wrong"; kd = gr(c["old"])+">"+gr(c["new"]); kinds[kd] += 1; sts[kd].add(k[0])
    T.eq(S_+" metrics", dict(kinds), m["changes"]); T.eq(S_+" metrics", {k: len(v) for k, v in sts.items()}, m["stories"]); T.eq(S_+" metrics", (len(cs), len({k[0] for k in cs})), (m["clashes"], m["clash_stories"]))
    def totals(keys):
        t = {}
        for k in keys:
            for (p, r), v in O[k].items():
                x = t.setdefault(p, {}).setdefault(r, Counter()); x.update({a: b for a, b in v.items()})
                for b in ("keep","accept"):
                    for s, y in full(O[k], p, r, b).items(): x[f"then_{b}_{s}"] += y
        return t
    def cmp(t, rec, tag):
        for p in rec:
            for r in rec[p]:
                for f in set(rec[p][r]) | set(t[p][r]): T.eq(S_+" policy totals", abs(t[p][r].get(f, 0)-rec[p][r].get(f, 0)) < .0011, True, tag+p+r+f)
    tt = totals(cs); cmp(tt, m["totals"], "")
    print(S_, {p: {r: {f: round(tt[p][r][f], 2) for f in ("right","wrong","then_keep_right","then_keep_wrong","then_accept_right","then_accept_wrong")} for r in ("right","five")} for p in tt})
    if S_ == "challenge":
        for f, rec in m["by_fault"].items(): cmp(totals([k for k in cs if hd["cases"][k[0]]["fault"] == f]), rec, f)
    for key, rec in m["differences_at_full_coverage"].items():
        ab, r = key.rsplit(", ", 1); a, b = ab.split(" - "); by = defaultdict(float)
        for k, o in O.items(): by[k[0]] += net(o, a, r)-net(o, b, r)
        T.eq(S_+" differences", round(sum(by.values()), 2), round(rec[0], 2) if abs(sum(by.values())-rec[0]) > .0011 else round(sum(by.values()), 2), key)
        if key.startswith("alert_first - keep") or key.startswith("accept - keep") or key.startswith("alert_first - difference") : print(S_, key, round(sum(by.values()), 3), "mine", boot(by.values(), 987654), "all stories" if S_ == "natural" else "", boot(by.values(), 11, 4000, 452-len(by)) if S_ == "natural" and "keep, right" in key or key == "alert_first - keep, five" and S_ == "natural" else "", "rec", rec, "signs", Counter((v > 1e-9)-(v < -1e-9) for v in by.values()))
    for key, rec in m["right_minus_wrong_at_full_coverage"].items():
        if ", else " in key: p, x = key.split(", else "); b, r = x.split(", "); v = sum(net(o, p, r, b) for o in O.values())
        else: v = sum(net(o, key, "right") for o in O.values())
        T.eq(S_+" right minus wrong", abs(v-rec[0]) < .0011, True, key)
    D = {(r["id"], r["slot"]): r for r in DET[S_]}
    for k, c in cs.items():
        d = D[k]; E, q, sex, facts, g = INFO[k[0]]; T.eq(S_+" claims", len(d["claims"]), len(c["no"]), str(k))
        for x in d["claims"]:
            z = tuple(x["claim"]); T.eq(S_+" claims", (x["true"], x["after_no"], sorted(x["in_policies"])), (z in facts or inv(z, sex) in facts, c["no"][z], sorted(p for p in PO if z in c["menu"][p])), str(k)+str(z))
        for x in d["outcomes"]:
            v = O[k][x["policy"], x["checker"]]; T.eq(S_+" claims", all(abs(v.get(f, 0)-x.get(f, 0)) < 1e-5 for f in ("right","wrong","deferred","checks")), True, str(k)+x["policy"])
    # true in the family though not stated: does the reference for a claim differ from what the true links imply?
    un = Counter()
    for k, c in cs.items():
        E, q, sex, facts, g = INFO[k[0]]
        for z in c["no"]:
            if not (z in facts or inv(z, sex) in facts): un["false claims"] += 1; a = ans(facts, z[:2], RULES)[0]; un["false claim yet implied by true links"] += a == z[2]; un["implied and in alert_first menu"] += a == z[2] and z in c["menu"]["alert_first"]; un["no stated link for the pair"] += not any(f[:2] == z[:2] for f in facts)
    print(S_, "claims", sum(len(c["no"]) for c in cs.values()), dict(un))
cs, O = RES["natural"]
g_ = lambda k, r: net(O[k], "alert_first", r)-net(O[k], "keep", r)
per = [(k[0][:6], k[1], ("R" if O[k]["keep","right"]["right"] else "W")+("R" if O[k]["accept","right"]["right"] else "W"), len(cs[k]["menu"]["alert_first"]), len(cs[k]["menu"]["alert_only"]), round(g_(k, "right"), 2)) for k in cs]; print(per)
by = defaultdict(float)
for k in cs: by[k[0]] += g_(k, "right")
print("leave one story out", round(min(sum(by.values())-v for v in by.values()), 2), "share of top story", sorted(by.values())[-5:], sorted(by.values())[:4], "by slot", {s: round(sum(g_(k, "right") for k in cs if k[1] == s), 2) for s in {k[1] for k in cs}}, Counter(k[1] for k in cs))
# single hash choice instead of the average
def hashnet(k, p):
    r = next(x for x in CJ["rows"]["natural"] if (x["id"], x["slot"]) == k); n = r["picks"][p]; E, q, sex, facts, g = INFO[k[0]]; c = cs[k]
    if n is None: a = None
    else: a_, b_, w = n.split("|"); z = (int(a_), int(b_), w); a = None if z in facts or inv(z, sex) in facts else c["no"][z]
    a = c["old"] if a is None else a; return 1 if a == g else -1
print("hash choice alert_first - keep", sum(hashnet(k, "alert_first")-net(O[k], "keep", "right") for k in cs))
# accept as fallback vs keep
bb = defaultdict(float)
for k in cs: bb[k[0]] += net(O[k], "alert_first", "right", "accept")-net(O[k], "keep", "right")
print("alert_first else accept - keep", round(sum(bb.values()), 2), boot(bb.values(), 5)); bb = defaultdict(float)
for k in cs: bb[k[0]] += net(O[k], "difference", "right")-net(O[k], "keep", "right")
print("difference else keep - keep", round(sum(bb.values()), 2), boot(bb.values(), 5))
# challenge dependence: distinct families among cases
fam = Counter(dg([sorted(map(list, INFO[k[0]][3])), INFO[k[0]][2]]) for k in rows["challenge"]); fc = Counter(dg([sorted(map(list, INFO[k[0]][3])), INFO[k[0]][2]]) for k in RES["challenge"][0]); print("challenge distinct true graphs", len(fam), "of", sum(fam.values()), "among clashes", len(fc), "of", sum(fc.values()))
cs2, O2 = RES["challenge"]
for r in ("right","five"):
    fb = defaultdict(float)
    for k in cs2: fb[dg([sorted(map(list, INFO[k[0]][3])), INFO[k[0]][2]])] += net(O2[k], "alert_first", r)-net(O2[k], "keep", r)
    print("challenge alert_first - keep by graph", r, round(sum(fb.values()), 2), boot(fb.values(), 5))
# overlaps
SP = re.compile(r"(?<=[.!?])\s+"); mk = lambda t: tuple(s.strip() for s in SP.split(re.sub(r"\[[^\]]+\]", "X", t.lower())) if s.strip())
pi = L(R+"items.json"); a, b = {mk(i["text"]) for i in it.values()}, {mk(i["text"]) for i in pi}; h1, h2 = Counter(frozenset(i["people"]) for i in it.values()), {frozenset(i["people"]) for i in pi}
print("wordings shared", len(a & b), "natural distinct", len(a), "panel", len(b), "households shared", len(set(h1) & h2), "natural distinct households", len(h1), "ids shared", len(set(it) & {i["id"] for i in pi}))
sa, sb = {s for t in a for s in t}, {s for t in b for s in t}; print("masked sentences shared", len(sa & sb), len(sa), len(sb))
gp = L(S+"gold.json")["stories"]; wn = {tuple(g["words"]) for g in gd.values()}; print("word chains distinct natural", len(wn), "shared with panel", len(wn & {tuple(g["words"]) for g in gp.values()}))
n = {len(g["words"]) for g in gd.values()}; print("lengths", n, "all read once", Counter(r["id"] for r in pan).most_common(1)[0][1], len(pan), set(it) == {r["id"] for r in pan} == set(gd), "same_bits", all(r["same_bits"] for r in pan))
T.show(); json.dump(dict(n=T.n, bad=T.bad), open("<WORK>/brain015/review/p3.json", "w")); print("sec", round(time.perf_counter()-t0, 1))
