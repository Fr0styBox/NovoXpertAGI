"""python -B recount.py ROUTE   -> part-ROUTE.json   (join.py puts the parts together)"""
from own import *
import random, time, glob
from math import ceil, floor
route = sys.argv[1]; reader, readout = route.split("-"); T0 = time.time()
eps = {e["episode"]: e for e in load(RUN + "episodes.json")}
gold, answers = load(SEALED + "gold.json"), load(SEALED + "answers.json")
items = {i["id"]: i for i in load(RUN + "items.json")}
sib = defaultdict(list)
for s in load(RUN + "siblings.json"): sib[s["episode"]].append(s["id"])
locked = load(RUN + f"locked-{route}.json")
out = dict(route=route, digest_ok=dig(locked["episodes"]) == locked["digest"])
rows = {n: r for n, r in locked["episodes"].items() if r["panel"] == "challenge"}
need = {u for n in rows for u in sib[n]} | {u for r in rows.values() for u in r["seen"]["standard"]}
G = {r["id"]: graph(r, readout) for r in lines(RUN + f"panel-{reader}.jsonl") if r["id"] in need}
ask = {u: tuple(items[u]["people"].index(x) for x in items[u]["question"]) for u in need}
print("loaded", round(time.time() - T0, 1), flush=True)

# truth of the slots, gold answers of the held-out problems, references, by my own solver on the true links
bad = dict(truth=0, sibling_gold=0, composition=0); full = dict(TYPE_RULES)
for n, r in rows.items():
    bad["truth"] += tuple(gold["truth"][n]) != tuple(TYPE_RULES[SLOTS[s][0]] for s in r["pair"])
    for u in sib[n]:
        bad["sibling_gold"] += pick(closure([tuple(e) for e in gold["stories"][u]["edges"]], full), *ask[u]) != gold["stories"][u]["answer"]
    for u in r["seen"]["standard"]:
        c = closure([tuple(e) for e in gold["stories"][u]["edges"]], full)
        for k, x in answers[u].items():
            bad["composition"] += pick(c, *map(int, k.split(","))) != x["composition"]
out["reference_mismatches"] = bad
print("refs", bad, round(time.time() - T0, 1), flush=True)

# forecasts of every challenge question in every world, answers and proof slots
bad = dict(checked=0, answers=0, slots=0, direct_unknown=0)
for n, r in rows.items():
    S = r["seen"]; pair = r["pair"]; T = [table(pair, dict(enumerate(w))) for w in S["worlds"]]; at = defaultdict(list)
    for u, x in S["standard"].items(): at[u].append((x, ask[u]))
    for v, x in S["other"].items(): at[S["where"][v][0]].append((x, tuple(S["where"][v][1:])))
    for u, qs in at.items():
        for i, t in enumerate(T):
            c = closure(G[u], t)
            for x, (a, b) in qs:
                bad["checked"] += 1
                ans, sl = proof_slots(c, t, pair, a, b)
                if route != "21101-B" and any({p, q} == {a, b} for p, q, _ in G[u]) and "." in x[0]:
                    bad["direct_unknown"] += 1; ans, sl = None, []
                bad["answers"] += ans != x[2][i]; bad["slots"] += sl != sorted(x[3][i])
out["forecast_check"] = bad
print("forecasts", bad, round(time.time() - T0, 1), flush=True)

# every table entry of the challenge panel
mine, diff, n_ = {}, 0, 0
for f in sorted(glob.glob(RUN + f"tables-{reader}.*.jsonl")):
    for t in lines(f):
        n = t["episode"]
        if n in rows:
            rules = {int(x.split("=")[0]): x.split("=")[1] for x in t["rules"].split(",") if x}
            a = pick(closure(G[t["case"]], table(rows[n]["pair"], rules)), *ask[t["case"]])
            mine[n, t["rules"], t["case"]] = a; n_ += 1; diff += a != t["by"][readout]
out["tables"] = dict(entries=n_, different=diff)
print("tables", out["tables"], round(time.time() - T0, 1), flush=True)
kept = {}
def util(n, rules):
    if (n, rules) not in kept:
        s = 0
        for u in sib[n]:
            a, g = mine[n, rules, u], gold["stories"][u]["answer"]
            s += 0 if a is None else 1 if a == g else -1
        assert len(sib[n]) == 48
        kept[n, rules] = s / 48
    return kept[n, rules]

# strata
raw = lambda x: x["tree"] if x["in_tree"] else x["composition"]
def strict(x):
    c = x["composition"]
    return None if c is None or (x["in_tree"] and x["tree"] != c) else c
chosen, allh, census = {}, defaultdict(list), dict(episodes=len(rows), pairs=len({r["twin"] for r in rows.values()}), histories=0)
theirs = {}
for f in glob.glob(RUN + f"histories-{route}.*.jsonl"):
    for h in lines(f):
        if h["panel"] == "challenge": theirs[h["episode"], h["snapshot"]] = h
gate_bad = 0; stratum_bad = 0; hist = {}
for n, r in sorted(rows.items()):
    S, truth = r["seen"], tuple(gold["truth"][n]); W = [tuple(w) for w in S["worlds"]]; w = World(W)
    q = {u: Q(x) for u, x in {**S["standard"], **S["other"]}.items()}
    def entry(u, S=S):
        d, a, b = S["where"][u] if u in S["where"] else (u, *ask[u])
        return answers[d][f"{a},{b}"]
    say = {u: raw(entry(u)) for u in S["standard"]}; fw = [i for i, x in enumerate(W) if x != truth]
    info = defaultdict(lambda: dict(kinds=set(), tiers=[]))
    for f in r["flow"]:
        if f["second"]:
            for b, sid in f["snapshots"].items():
                ok = (f["first"] == say[r["prior"]], b == say[f["second"]]); K = info[sid]["kinds"]
                K.add("clean" if all(ok) else "one receipt false" if any(ok) else "both false")
                if not all(ok) and any(q[r["prior"]].f[i] == f["first"] and q[f["second"]].f[i] == b for i in fw): K.add("one false world")
    for c in r["coherent"]:
        info[c["snapshot"]]["kinds"]
        if all(a != b for a, b in zip(W[c["world"]], truth)): info[c["snapshot"]]["tiers"].append(c["tier"])
    used_bank = {*r["menu"], *r["unscreened"]}
    for sid, x in info.items():
        s = r["snapshots"][sid]; rec = [(q[u], a) for u, a in s["receipts"]]; lesson = w.gate(rec)
        gate_bad += key(lesson) != key({int(j): v for j, v in s["rules"].items()})
        flow_or_tier = bool(x["kinds"] or x["tiers"]); census["histories"] += flow_or_tier
        if len(lesson) != 2: continue
        wrong = [j for j, v in lesson.items() if v != truth[j]]
        st = "two wrong" if len(wrong) == 2 and x["tiers"] else "mixed" if len(wrong) == 1 and x["kinds"] - {"both false"} else "clean" if not wrong and "clean" in x["kinds"] else None
        t = theirs.get((n, sid)); stratum_bad += (t["stratum"] if t else None) != st
        wide = "mixed" if len(wrong) == 1 else None
        if not st and not wide: continue
        bank = sorted(used_bank - {u for u, _ in s["receipts"]})
        std = [q[u] for u in bank]; H = History(n, sid, w, lesson, rec, std, std + [q[v] for v in sorted(S["other"]) if S["where"][v][0] in bank])
        d = dict(ep=n, pair=r["twin"], sid=sid, H=H, wrong=wrong, kinds=x["kinds"], entry=entry, fw=fw, q=q, tree=s["cover"], old=s["cover_old"], st=st)
        allh[wide or st].append(d)
        if st:
            o = (min(x["tiers"]) if st == "two wrong" else 0, dig(["brain-019", "stratum", n, st, sid]))
            if (n, st) not in chosen or o < chosen[n, st][0]: chosen[n, st] = o, d
strata = {s: [d for (n, k), (_, d) in sorted(chosen.items()) if k == s] for s in ("clean", "mixed", "two wrong")}
out["census"] = dict(census, gate_mismatches=gate_bad, stratum_mismatches=stratum_bad, chosen={s: dict(histories=len(v), episodes=len({d["ep"] for d in v}), pairs=len({d["pair"] for d in v}), pair_ids=sorted({d["pair"] for d in v})) for s, v in strata.items()}, all_mixed=len(allh["mixed"]), all_mixed_registered=sum(d["st"] == "mixed" for d in allh["mixed"]))
if route == "21101-B":
    pub = {(x["episode"], x["stratum"]): x["snapshot"] for x in load(RUN + "strata.json")}
    out["census"]["chosen_equal_strata_json"] = pub == {k: d["sid"] for k, (_, d) in chosen.items()}
print("census", out["census"], round(time.time() - T0, 1), flush=True)

# every branch of the locked trees of the chosen histories, my own choice of each question
bad = dict(nodes=0, first=0, second=0, target=0, uniform=0, eligible=0)
term = lambda z: None if z == "?" else z
def walk(d, tree, old):
    H = d["H"]; a, inf = H.first()
    bad["nodes"] += 1; bad["first"] += (a and a.uid) != (tree and tree["ask"])
    if not tree or not a or a.uid != tree["ask"]: return
    def check(obs, th):
        t, u, E, un, why = H.third(obs); th = th or {}
        bad["nodes"] += 1; bad["target"] += t != th.get("target"); bad["uniform"] += u != th.get("uniform"); bad["eligible"] += E != (th.get("eligible") or [])
    for z, step in tree["next"].items():
        p = H.second(a, inf, term(z), old); bad["nodes"] += 1; bad["second"] += (p and p.uid) != step["ask"]
        if p is None or p.uid != step["ask"]: check([(a, term(z))], step.get("third")); continue
        for y, th in step["next"].items(): check([(a, term(z)), (p, term(y))], th)
for s in strata:
    for d in strata[s]: walk(d, d["tree"], False); walk(d, d["old"], True)
out["tree_check"] = bad
print("trees", bad, round(time.time() - T0, 1), flush=True)

# dialogues
ARMS = ("N", "U", "R-matched", "W", "D", "F3", "UNI")
rule_bad = 0; compared = 0
def run(d, old=False):
    n = d["ep"]; truthful = lambda u: strict(d["entry"](u))
    got, note = d["H"].play(truthful, old)
    d["truthful"], d["note"] = {a: key(got[a]) for a in ARMS}, note
    d["u"] = {a: util(n, d["truthful"][a]) for a in ARMS}
    d["fw_u"] = {a: 0.0 for a in ARMS}; d["fw_rules"] = {a: defaultdict(float) for a in ARMS}
    if not old:
        for i in d["fw"]:
            g, _ = d["H"].play(lambda u: d["q"][u].f[i])
            for a in ARMS: d["fw_rules"][a][key(g[a])] += 1 / len(d["fw"]); d["fw_u"][a] += util(n, key(g[a])) / len(d["fw"])
worst = 0
for s in strata:
    for d in strata[s]:
        run(d); t = theirs[d["ep"], d["sid"]]["conditions"]
        for a in ARMS:
            compared += 2; rule_bad += t["truthful"][a] != {d["truthful"][a]: 1.0}
            x, y = t["one false world"][a], d["fw_rules"][a]
            e = max([abs(x.get(k, 0) - y.get(k, 0)) for k in {*x, *y}]); worst = max(worst, e); rule_bad += e > 1e-9
out["served_rules"] = dict(compared=compared, different=rule_bad, largest_probability_difference=worst)

rng = random.Random(f"recount-019-independent/{route}")
def study(ds, f):
    by = defaultdict(lambda: defaultdict(list))
    for d in ds: by[d["pair"]][d["ep"]].append(f(d))
    v = {p: sum(sum(x) / len(x) for x in e.values()) / len(e) for p, e in sorted(by.items())}; x = list(v.values()); k = len(x)
    if not k: return dict(pairs=0)
    b = sorted(sum(rng.choices(x, k=k)) / k for _ in range(10000))
    top = max(x); rest = sorted(x)[:-1]
    return dict(mean=sum(x) / k, interval=[b[floor(250)], b[ceil(9750) - 1]], pairs=k, up=sum(y > 1e-12 for y in x), down=sum(y < -1e-12 for y in x), without_best_pair=sum(rest) / len(rest) if rest else None, by_pair={p: round(y, 9) for p, y in v.items()})
M = load(RUN + "metrics.json")[route]["challenge"]; comp = []
P = [(s, "truthful", a, b) for s in strata for a, b in (("F3", "UNI"), ("F3", "U"), ("F3", "N"), ("F3", "W"), ("W", "R-matched"), ("D", "U"))] + [(s, "one false world", "F3", "U") for s in strata]
res = {}
for s, c, a, b in P:
    k = "u" if c == "truthful" else "fw_u"; m = study(strata[s], lambda d: d[k][a] - d[k][b]); y = M[s]["contrasts"][c][f"{a} - {b}"]
    m["reported"] = {z: y.get(z) for z in ("mean", "interval", "pairs", "without_best_pair")}
    if m["pairs"]:
        m["difference_mean"] = abs(m["mean"] - y["mean"]); m["difference_without_best"] = abs(m["without_best_pair"] - y["without_best_pair"]); m["difference_interval"] = max(abs(p - q) for p, q in zip(m["interval"], y["interval"]))
        m["difference_by_pair"] = max(abs(v - y["by_pair"][p]) for p, v in m["by_pair"].items())
    res[f"{s} | {c} | {a} - {b}"] = m
out["contrasts"] = res
out["levels"] = {s: {c: {a: study(strata[s], lambda d: d[k][a])["mean"] for a in ARMS} for c, k in (("truthful", "u"), ("one false world", "fw_u"))} for s in strata if strata[s]}
out["largest_level_difference"] = max(abs(v - M[s]["arms"][c][a]["utility"]) for s, x in out["levels"].items() for c, y in x.items() for a, v in y.items())
out["largest_difference"] = {k: max(m.get(k, 0) for m in res.values()) for k in ("difference_mean", "difference_by_pair", "difference_without_best", "difference_interval")}

# the third question
def thirds(ds):
    why, L = defaultdict(int), []
    for d in ds:
        o = d["note"]
        if not o["target"]: why[o["why"]] += 1; continue
        v = [util(d["ep"], o["after"][u]) for u in o["eligible"]]
        L.append(dict(episode=d["ep"], pair=d["pair"], calls=len(o["asked"]), eligible=len(v), families=len({d["H"].by[u].fam for u in o["eligible"]}), same_choice=o["target"] == o["uniform"], F3=d["u"]["F3"], UNI=d["u"]["UNI"], R=d["u"]["R-matched"], U=d["u"]["U"], N=d["u"]["N"], W=d["u"]["W"], best=max(v), worst=min(v), distinct_rule_sets=len(set(o["after"].values())), rules_equal=d["truthful"]["F3"] == d["truthful"]["UNI"],
                      target_reply_unknown=strict(d["entry"](o["target"])) is None, unused=len(o["unused"]), unused_best=max(util(d["ep"], x) for x in o["any"].values()), unused_worst=min(util(d["ep"], x) for x in o["any"].values())))
    return dict(histories=len(ds), asked=len(L), more_than_one_eligible=sum(x["eligible"] > 1 for x in L), different_choice=sum(not x["same_choice"] for x in L), any_eligible_differs_from_F3=sum(abs(x["best"] - x["F3"]) > 1e-12 or abs(x["worst"] - x["F3"]) > 1e-12 for x in L), no_third=dict(why), rows=L)
out["third"] = {s: thirds(v) for s, v in strata.items()}
# what the truth would need: were both wrong and right slots contradicted at all in mixed histories
out["mixed_status"] = {k: sum(d["note"]["status"] == k for d in strata["mixed"]) for k in ("kept", "disputed", "conflict")}
out["mixed_detail"] = [dict(episode=d["ep"], calls=len(d["note"]["asked"]), unknown=sum(t is None for _, t in d["note"]["asked"]), status=d["note"]["status"], why=d["note"]["why"], served={a: len([x for x in d["truthful"][a].split(",") if x]) for a in ARMS}, u=d["u"]) for d in strata["mixed"]]

# other readings of the plan
alt = {}
for name, ds in (("every registered mixed history", [d for d in allh["mixed"] if d["st"] == "mixed"]), ("every mixed history, two unrelated false receipts and coherent pairs too", allh["mixed"])):
    for d in ds: d.get("u") or run(d)
    alt[name] = dict(study(ds, lambda d: d["u"]["F3"] - d["u"]["UNI"]), third={k: v for k, v in thirds(ds).items() if k != "rows"}, by_eligible_extremes=dict(F3_minus_worst=study(ds, lambda d: d["u"]["F3"] - min([util(d["ep"], x) for x in d["note"]["after"].values()] or [d["u"]["F3"]]))["mean"], F3_minus_best=study(ds, lambda d: d["u"]["F3"] - max([util(d["ep"], x) for x in d["note"]["after"].values()] or [d["u"]["F3"]]))["mean"]))
ds = [dict(d) for d in strata["mixed"]]
for d in ds: run(d, True)
y = M["mixed"]["contrasts"]["truthful"]["F3, old recovery - UNI, old recovery"]
alt["recovery question in the 01.8 order"] = dict(study(ds, lambda d: d["u"]["F3"] - d["u"]["UNI"]), third=thirds(ds), reported={z: y[z] for z in ("mean", "interval")})
out["alternatives"] = alt
out["seconds"] = round(time.time() - T0, 1)
json.dump(out, open(f"<local>", "w"), indent=1)
print({k: out[k] for k in ("served_rules", "largest_difference", "largest_level_difference", "mixed_status")}, {s: {k: v for k, v in t.items() if k != "rows"} for s, t in out["third"].items()}, {k: (v["mean"], v["interval"]) for k, v in alt.items()}, out["seconds"])
