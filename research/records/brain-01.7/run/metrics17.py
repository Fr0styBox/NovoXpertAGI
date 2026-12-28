"""Counts, pair averages and the frozen decision rule from the stored rows. python -B metrics17.py [folder sealed]"""
from common17 import *
from collections import Counter, defaultdict

ARMS = ("N", "U", "K", "B", "B again", "D", "T", "R", "H", "V", "C", "Cv", "T preview", "E", "E+", "U safe", "D safe", "T safe", "R safe", "C safe")


def answers(run, table, cases):
    """{arm: {case: answer}} of one stored run. `safe` is the conservative view: one definite answer under every admissible branch."""
    at = lambda rules: {c: table[run["episode"], c, key(rules)] for c in cases}
    A = run["arms"]
    out = {"N": at({}), "U": at(A["U"]["lesson"])}
    out["K"] = {c: out["N"][c] if out["N"][c] is not None else out["U"][c] for c in cases}
    out["B"], out["B again"] = at({}) if A["B"].get("removed") else out["U"], out["U"]
    for a in ("D", "T", "R", "H", "V", "C", "Cv"):
        out[a] = at(A[a]["served"])
    out["T preview"] = at(A["T"]["preview"]) if A["T"]["preview"] and not A["T"]["served"] else out["T"]
    out["E"], out["E+"] = at(spare_only(A["T"], {})), at(spare_only(A["R"], A["R"]["candidate"]))
    for a in "UDTRC":
        b = [at(x) for x in A[a]["branches"]] or [out["N"]]
        out[a + " safe"] = {c: settle([x[c] for x in b]) for c in cases}
    return out


def spare_only(arm, candidate):
    """Ours, exploratory: if the live observations rule out the value of one slot by itself, take away that slot and leave the other one where it was.
    A dispute that names no slot keeps the whole lesson away, as in the kit."""
    if arm["status"] != "DISPUTED" or "EXCLUDED" not in arm["flags"].values():
        return arm["served"]
    return {**{j: v for j, v in arm["lesson"].items() if arm["flags"][j] != "EXCLUDED"}, **candidate}


def grade(gold, x):
    return ("quiet" if x is None else "accepted") if gold is None else "open" if x is None else "right" if x == gold else "wrong"


def moves(gold, x, y):
    """Counts of old -> new grades over the cases, and the net change in right minus wrong (unsupported acceptances apart)."""
    c = Counter(f"{grade(gold[u], x[u])}->{grade(gold[u], y[u])}" for u in x if x[u] != y[u])
    value = lambda g: (g == "right") - (g == "wrong")
    return dict(moves=dict(sorted(c.items())), net=sum(n * (value(k.split("->")[1]) - value(k.split("->")[0])) for k, n in c.items()))


def main(folder=HERE, sealed=BASE / "sealed"):
    folder, sealed = Path(folder), Path(sealed)
    G = load(sealed / "gold.json")
    gold, truth = {u: x["answer"] for u, x in G["stories"].items() if x["role"] == "sibling"}, G["truth"]
    eps = load(folder / "locked.json")["episodes"]
    table, cases, touched, by = {}, defaultdict(set), Counter(), defaultdict(set)
    for t in rows(folder / "tables.jsonl"):
        table[t["episode"], t["case"], t["rules"]] = t["answer"]
        cases[t["episode"]].add(t["case"]); by[t["episode"], t["case"]].add(t["answer"])
    cases = {n: sorted(c) for n, c in cases.items()}
    out = dict(sensitive={n: dict(supported=sum(len(by[n, c]) > 1 and gold[c] is not None for c in cs), unsupported=sum(len(by[n, c]) > 1 and gold[c] is None for c in cs), cases=len(cs)) for n, cs in cases.items()})
    runs = rows(folder / "runs.jsonl")
    main_ = [r for r in runs if r["checker"] == "truthful" and r["first"] == "rank" and r["second"] is None]
    kept = {}
    per = []
    for r in main_:
        n = r["episode"]
        a = answers(r, table, cases[n])
        kept[r["snapshot"]] = a
        asked = r["arms"]["R"]["asked"]
        contradicted = bool(asked) and asked[0][2] not in (None, asked[0][1])
        cand = r["arms"]["R"]["candidate"] if contradicted else {}
        t = {str(j): v for j, v in enumerate(truth[n])}
        lesson = r["arms"]["U"]["lesson"]
        per.append(dict(episode=n, twin=r["twin"], snapshot=r["snapshot"], grade=r["grade"], slots=r["slots"], clean="clean" in r["kinds"], first=bool(asked), extended=r["extended"], contradicted=contradicted,
                        reading_changes_forecast=r.get("reading_changes_forecast"), second=len(asked) > 1, second_extended=r["arms"]["R"].get("extended"), earned=len(cand), earned_right=sum(t[j] == v for j, v in cand.items()), repaired_slots=sum(t[j] == v and lesson.get(j) not in (None, v) for j, v in cand.items()), good_slots_kept=sum(t[j] == v and lesson.get(j) == v for j, v in cand.items()),
                        score={x: dict(Counter(grade(gold[c], y) for c, y in a[x].items())) for x in ARMS},
                        **{f"{x} vs {y}": moves(gold, a[y], a[x]) for x, y in (("R", "V"), ("R", "H"), ("R", "U"), ("R", "N"), ("H", "V"), ("T", "D"), ("B", "U"), ("C", "Cv"), ("C", "R"), ("R safe", "V"), ("R safe", "U"), ("T safe", "V"), ("T preview", "T"), ("K", "U"), ("E", "T"), ("E+", "R"), ("E+", "V"), ("E+", "U"))}))
    clean = {p["episode"]: p for p in per if p["clean"]}
    save(folder / "lessons.json", per)
    mean = lambda x: sum(x) / len(x) if x else None
    def by_pair(rows_, f):
        """snapshots -> episodes -> pairs"""
        e = defaultdict(list)
        for p in rows_:
            e[p["twin"], p["episode"]].append(f(p))
        q = defaultdict(list)
        for (t, _), v in e.items():
            q[t].append(mean(v))
        return {t: round(mean(v), 4) for t, v in sorted(q.items())}
    groups = {g: [p for p in per if (p["grade"] == g if g in ("mixed", "wrong") else p["clean"])] for g in ("mixed", "wrong", "clean")}
    out["funnel"] = {g: dict(lessons=len(x), first_question=sum(p["first"] for p in x), standard_first=sum(p["first"] and not p["extended"] for p in x), contradicted=sum(p["contradicted"] for p in x), contradicted_by_reading=sum(bool(p["contradicted"] and p["reading_changes_forecast"]) for p in x), second_question=sum(p["second"] for p in x), slot_earned=sum(p["earned"] > 0 for p in x), all_earned_right=sum(p["earned"] > 0 and p["earned"] == p["earned_right"] for p in x), changed_rule_repaired=sum(p["repaired_slots"] > 0 for p in x), good_slot_kept=sum(p["good_slots_kept"] > 0 for p in x)) for g, x in groups.items()}
    out["totals"] = {g: {a: dict(sum((Counter(p["score"][a]) for p in x), Counter())) for a in ARMS} for g, x in groups.items()}
    names = [k for k in per[0] if " vs " in k] if per else []
    out["contrasts"] = {g: {c: dict(moves=dict(sum((Counter(p[c]["moves"]) for p in x), Counter())), net=sum(p[c]["net"] for p in x), pairs=by_pair(x, lambda p, c=c: p[c]["net"])) for c in names} for g, x in groups.items()}
    std = [p for p in groups["mixed"]]
    out["R vs V, standard questions only"] = by_pair(std, lambda p: 0 if p["extended"] or p["second_extended"] else p["R vs V"]["net"])
    # Informative pair, frozen: a contradicted mixed lesson, and a sibling whose answer differs between V and the matched clean lesson.
    informative = []
    for t in sorted({p["twin"] for p in per}):
        ok = [p for p in groups["mixed"] if p["twin"] == t and p["contradicted"]]
        informative += [t] if any(p["episode"] in clean and kept[p["snapshot"]]["V"][c] != kept[clean[p["episode"]]["snapshot"]]["U"][c] for p in ok for c in cases[p["episode"]]) else []
    out["informative_pairs"] = informative
    bad = lambda m: sum(n for k, n in m["moves"].items() if k.startswith("right->") or k.endswith("->wrong") or k.endswith("->accepted"))
    gain = out["contrasts"]["mixed"]["R vs V"]["pairs"]
    causal = []
    for r in main_:
        p = next(x for x in per if x["snapshot"] == r["snapshot"])
        if p["grade"] == "mixed" and p["repaired_slots"]:
            n, served, lesson = r["episode"], r["arms"]["R"]["served"], r["arms"]["U"]["lesson"]
            for j, v in served.items():
                if v == truth[n][int(j)] and lesson.get(j) not in (None, v):
                    less = {i: x for i, x in served.items() if i != j}
                    causal += [dict(episode=n, twin=r["twin"], snapshot=r["snapshot"], slot=j, case=c) for c in cases[n] if gold[c] is not None and table[n, c, key(served)] == gold[c] != table[n, c, key(less)] and kept[r["snapshot"]]["V"][c] != gold[c]]
    out["causal_changed_rule_transfers"] = dict(count=len(causal), distinct_cases=len({x["case"] for x in causal}), rows=causal)
    use = {t: v for t, v in gain.items() if t in informative}
    out["decision"] = dict(informative_pairs=len(informative), pairs_gaining=sum(v > 0 for v in use.values()), pairs_losing=sum(v < 0 for v in gain.values()), harm_against_V_mixed=sum(bad(p["R vs V"]) for p in groups["mixed"]), harm_against_V_clean=sum(bad(p["R vs V"]) for p in groups["clean"]), loss_on_clean_against_U=sum(n for p in groups["clean"] for k, n in p["R vs U"]["moves"].items() if k.startswith("right->")), causal=len(causal))
    d = out["decision"]
    d["answer_rule_met"] = d["informative_pairs"] >= 3 and d["pairs_gaining"] >= 3 and not d["pairs_losing"] and d["causal"] > 0 and not (d["harm_against_V_mixed"] + d["harm_against_V_clean"] + d["loss_on_clean_against_U"])
    d["reading"] = "inconclusive" if d["informative_pairs"] < 3 else "met, if every store and leak check passes" if d["answer_rule_met"] else "not met"
    # Other checkers and other first or second choices, always as snapshots -> episodes -> pairs and as totals.
    safety = defaultdict(dict)
    def tally(rs):
        t = defaultdict(float)
        for r in rs:
            n = r["episode"]
            k = r["episode"], json.dumps(sorted((a, r["arms"][a]["served"], r["arms"][a]["branches"], r["arms"][a]["preview"], r["arms"][a]["status"], r["arms"][a]["flags"], r["arms"][a]["candidate"]) for a in "UBDTRHVC") + [bool(r["arms"]["B"].get("removed"))], sort_keys=True)
            if k not in memo:
                a = answers(r, table, cases[n])
                memo[k] = {x: Counter(grade(gold[c], y) for c, y in a[x].items()) for x in ARMS}
            w = (r["weight"] if r["weight"] is not None else 1) * r["share"]
            for x in ("U", "V", "R", "R safe", "H", "T", "C", "E", "E+", "N"):
                for g, m in memo[k][x].items():
                    t[f"{x} {g}"] += w * m
        return {k: round(v, 2) for k, v in sorted(t.items()) if k.split()[-1] != "quiet"}
    memo = {}
    pick = lambda g, f: [r for r in runs if (r["grade"] == g if g != "clean" else "clean" in r["kinds"]) and f(r)]
    for g in ("mixed", "wrong", "clean"):
        safety[g]["noise 5 % at both stages"] = tally(pick(g, lambda r: r["checker"].startswith("noise")))
        worlds = sorted({r["checker"] for r in runs if r["checker"].startswith("false")})
        each = {}
        for r in pick(g, lambda r: r["checker"].startswith("false")):
            each.setdefault((r["episode"], r["snapshot"]), []).append(tally([r]))
        val = lambda t, a: t.get(a + " right", 0) - t.get(a + " wrong", 0) - t.get(a + " accepted", 0)
        safety[g]["common checker failure"] = dict(worlds=len(worlds), **{a: dict(mean=round(sum(mean([val(t, a) for t in ts]) for ts in each.values()), 2), worst=sum(min(val(t, a) for t in ts) for ts in each.values())) for a in ("U", "V", "R", "R safe", "E+", "N")})
        safety[g]["first by hash"] = tally(pick(g, lambda r: r["first"] == "hash"))
        safety[g]["first uniform"] = tally(pick(g, lambda r: r["first"] == "any first") + [r for r in pick(g, lambda r: r["first"] == "rank" and r["checker"] == "truthful" and r["second"] is None) if not r["arms"]["R"]["asked"]])
        safety[g]["truthful"] = tally(pick(g, lambda r: r["first"] == "rank" and r["checker"] == "truthful" and r["second"] is None))
        any2 = pick(g, lambda r: r["first"] == "rank, any second")
        with2 = {(r["episode"], r["snapshot"]) for r in any2}
        safety[g]["second uniform"] = tally(any2 + [r for r in pick(g, lambda r: r["first"] == "rank" and r["checker"] == "truthful" and r["second"] is None) if (r["episode"], r["snapshot"]) not in with2])
    out["safety"] = safety
    out["questions"] = {g: {a: sum(len(r["arms"][a]["asked"]) for r in pick(g, lambda r: r["first"] == "rank" and r["checker"] == "truthful" and r["second"] is None)) for a in "BDTRHVC"} for g in ("mixed", "wrong", "clean")}
    save(folder / "metrics.json", out)
    print(json.dumps({k: out[k] for k in ("sensitive", "funnel", "R vs V, standard questions only", "informative_pairs", "decision", "questions")}))
    for g in groups:
        print(g, {a: (s.get("right", 0), s.get("wrong", 0), s.get("open", 0), s.get("accepted", 0)) for a, s in out["totals"][g].items()})
        print("   R vs V", out["contrasts"][g]["R vs V"], "C vs Cv", out["contrasts"][g]["C vs Cv"])


if __name__ == "__main__":
    main(*sys.argv[1:])
