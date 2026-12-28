"""Counts, transitions, pair averages and the frozen decision rule from the stored rows. python -B metrics18.py [folder sealed [lite]]"""
from common18 import *
from collections import Counter, defaultdict
from policy18 import ARMS as LESSON
READ = ("A", "B", "C", "D", "J", "J0", "Q", "F", "X", "S")
CONTROL = ("N", "U", "V", "R", "E", "E+")


def grade(gold, x):
    return ("quiet" if x is None else "accepted") if gold is None else "open" if x is None else "right" if x == gold else "wrong"


value = lambda g: (g == "right") - (g == "wrong")
LOSS = lambda k: k.startswith("right->") or k.endswith("->wrong") or k.endswith("->accepted")


class Panel:
    def __init__(self, folder, sealed):
        G = load(sealed / "gold.json")
        self.gold, self.truth = {u: x["answer"] for u, x in G["stories"].items() if x["role"] == "sibling"}, G["truth"]
        self.at, self.cases = {}, defaultdict(set)
        for t in rows(folder / "tables.jsonl"):
            self.at[t["episode"], t["case"], t["rules"]] = t["by"]
            self.cases[t["episode"]].add(t["case"])
        self.cases = {n: sorted(c) for n, c in self.cases.items()}
        self.kept = {}

    def said(self, n, serve, arm, read):
        """{case: answer} of one lesson arm under one readout."""
        s = serve[arm]
        k = n, str(s), arm == "K", read
        if k not in self.kept:
            x = lambda c, r: self.at[n, c, r][read]
            if isinstance(s, list):
                a = {c: settle([x(c, r) for r in s]) for c in self.cases[n]}
            elif arm == "K":
                a = {c: x(c, "") if x(c, "") is not None else x(c, s) for c in self.cases[n]}
            else:
                a = {c: x(c, s) for c in self.cases[n]}
            self.kept[k] = a
        return self.kept[k]

    def score(self, a):
        return dict(Counter(grade(self.gold[c], y) for c, y in a.items()))

    def moves(self, x, y):
        """old -> new, counts and the cases behind them."""
        out = defaultdict(list)
        for c in x:
            if x[c] != y[c]:
                out[grade(self.gold[c], x[c]) + "->" + grade(self.gold[c], y[c])].append(c)
        return dict(out)


def net(m):
    return sum(len(c) * (value(k.split("->")[1]) - value(k.split("->")[0])) for k, c in m.items())


mean = lambda x: sum(x) / len(x) if x else None


def levels(rs, f):
    """Snapshots -> episodes -> pairs, equal weight at each level."""
    e = defaultdict(list)
    for r in rs:
        e[r["twin"], r["episode"]].append(f(r))
    q = defaultdict(list)
    for (t, _), v in e.items():
        q[t].append(mean(v))
    return dict(episodes={n: round(mean(v), 4) for (_, n), v in sorted(e.items())}, pairs={str(t): round(mean(v), 4) for t, v in sorted(q.items())})


def contrast(P, rs, old, new):
    """old, new: (lesson arm, readout)."""
    total, cases, by = Counter(), defaultdict(set), {}
    for r in rs:
        m = by[r["snapshot"]] = P.moves(P.said(r["episode"], r["serve"], *old), P.said(r["episode"], r["serve"], *new))
        for k, c in m.items():
            total[k] += len(c); cases[k] |= set(c)
    return dict(moves=dict(sorted(total.items())), distinct_cases={k: sorted(c) for k, c in sorted(cases.items())}, net=sum(map(net, by.values())), losses=sum(n for k, n in total.items() if LOSS(k)), **levels(rs, lambda r: net(by[r["snapshot"]])))


def main(folder=HERE, sealed=BASE / "sealed", lite=None):
    folder, sealed = Path(folder), Path(sealed)
    P, runs, out = Panel(folder, sealed), rows(folder / "runs.jsonl"), {}
    main_ = [r for r in runs if r["first"] == "rank" and r["second"] is None]
    route = lambda x: [r for r in main_ if r["route"] == x]
    S = route("strict")
    pick = lambda g, rs: [r for r in rs if ("clean" in r["kinds"] if g == "clean" else r["grade"] == g)]
    groups = ("mixed", "wrong", "clean", "stress")
    reads = READ if not lite else ("A",)
    def totals(rs, arms, rd):
        return {a: {d: dict(sum((Counter(P.score(P.said(r["episode"], r["serve"], a, d))) for r in rs), Counter())) for d in rd} for a in arms}
    out["lessons"] = {g: len(pick(g, S)) for g in groups}
    out["totals"] = {g: totals(pick(g, S), LESSON, reads) for g in groups}
    truth = lambda r: {str(j): v for j, v in enumerate(P.truth[r["episode"]])}
    funnel = lambda rs: dict(lessons=len(rs), first_question=sum(bool(r["arms"]["R"]["asked"]) for r in rs), unknown_replies=sum(x[2] is None for r in rs for x in r["arms"]["R"]["asked"]), contradicted=sum(r["arms"]["R"]["status"] == "DISPUTED" for r in rs), second_question=sum(len(r["arms"]["R"]["asked"]) > 1 for r in rs), slot_earned=sum(bool(r["arms"]["R"]["candidate"]) for r in rs),
                             earned_wrong=sum(truth(r)[j] != v for r in rs for j, v in r["arms"]["R"]["candidate"].items()), changed_rule_repaired=sum(any(truth(r)[j] == v != r["arms"]["U"]["lesson"].get(j, v) for j, v in r["arms"]["R"]["candidate"].items()) for r in rs), contradicted_by_reading=sum(r["arms"]["R"]["status"] == "DISPUTED" and bool(r.get("reading_changes_forecast")) for r in rs))
    out["funnel"] = {x: {g: funnel(pick(g, route(x))) for g in groups} for x in (("strict",) if lite else ("strict", "raw reference", "input hold"))}
    out["R against V"] = {g: {d: contrast(P, pick(g, S), ("V", d), ("R", d)) for d in reads} for g in groups}
    if lite:
        save(folder / "metrics.json", out)
        for g in groups[:3]:
            print(g, out["lessons"][g], {a: out["totals"][g][a]["A"] for a in CONTROL})
        return
    # Readouts with the lesson arm held fixed, and the interaction of B and C.
    out["readout against A"] = {g: {a: {d: contrast(P, pick(g, S), (a, "A"), (a, d)) for d in reads if d != "A"} for a in CONTROL} for g in groups}
    val = lambda r, a, d: net_of(P.score(P.said(r["episode"], r["serve"], a, d)))
    out["interaction D-B-C+A under R"] = {g: levels(pick(g, S), lambda r: val(r, "R", "D") - val(r, "R", "B") - val(r, "R", "C") + val(r, "R", "A")) for g in groups}
    out["exploratory"] = {g: {d: {"R": contrast(P, pick(g, S), ("R", "D"), ("R", d)), "clean lesson against A/U": contrast(P, pick(g, S), ("U", "A"), ("R", d))} for d in ("J", "J0", "Q")} for g in groups}
    # Every sibling once, with the true values of both slots: the readouts alone, without any lesson effect.
    full = {n: key({j: v for j, v in enumerate(t)}) for n, t in P.truth.items()}
    out["true rules, every sibling once"] = {d: dict(Counter(grade(P.gold[c], P.at[n, c, full[n]][d]) for n, cs in P.cases.items() for c in cs)) for d in reads}
    out["true rules, moves from A"] = {}
    for d in reads[1:]:
        m = defaultdict(list)
        for n, cs in P.cases.items():
            for k, c in P.moves({c: P.at[n, c, full[n]]["A"] for c in cs}, {c: P.at[n, c, full[n]][d] for c in cs}).items():
                m[k] += c
        out["true rules, moves from A"][d] = {k: sorted(v) for k, v in sorted(m.items())}
    # The decision, frozen in the plan. The step that needs the disk (withdrawal) is added by final18.py.
    clean = {r["episode"]: r for r in pick("clean", S)}
    informative = sorted({r["twin"] for r in pick("mixed", S) if r["arms"]["R"]["status"] == "DISPUTED" and r["episode"] in clean and any(P.said(r["episode"], r["serve"], "V", "D")[c] != P.said(r["episode"], clean[r["episode"]]["serve"], "U", "D")[c] for c in P.cases[r["episode"]])})
    main_c = out["R against V"]["mixed"]["D"]
    checks = {"D/R against D/V, mixed": main_c, "D/R against D/V, clean": out["R against V"]["clean"]["D"], "D/R against A/R, mixed": contrast(P, pick("mixed", S), ("R", "A"), ("R", "D")), "D/R against A/R, clean": contrast(P, pick("clean", S), ("R", "A"), ("R", "D")), "clean D/R against A/U": contrast(P, pick("clean", S), ("U", "A"), ("R", "D"))}
    out["decision"] = dict(informative_pairs=informative, pairs_gaining=[t for t, v in main_c["pairs"].items() if v > 0 and int(t) in informative], pairs_losing=[t for t, v in main_c["pairs"].items() if v < 0], losses={k: c["losses"] for k, c in checks.items()},
                           loss_kinds={k: {m: [n, len(c["distinct_cases"][m])] for m, n in c["moves"].items() if LOSS(m)} for k, c in checks.items()}, D_loses_a_valid_answer_somewhere={g + "/" + a: n for g in groups for a in CONTROL for n in [sum(len(x) for k, x in out["readout against A"][g][a]["D"]["distinct_cases"].items() if k.startswith("right->"))] if n})
    x = out["decision"]
    x["rule_without_disk"] = len(informative) >= 3 and len(x["pairs_gaining"]) >= 3 and not x["pairs_losing"] and not sum(x["losses"].values())
    x["reading"] = "inconclusive" if len(informative) < 3 else "met, local, if disk and leak checks pass" if x["rule_without_disk"] else "not met"
    # Secondary: other reply rules, other first and second choices.
    out["other routes"] = {t: {g: totals(pick(g, route(t)), CONTROL + ("G",), ("A", "D")) for g in groups} for t in ("raw reference", "input hold")}
    part = lambda how: [r for r in runs if r["route"] == "strict" and r["first"] == how and r["second"] is None] if how != "rank, any second" else [r for r in runs if r["first"] == how]
    def weighted(rs, rd="A"):
        c = defaultdict(float)
        for r in rs:
            for a in CONTROL:
                for g, n in P.score(P.said(r["episode"], r["serve"], a, rd)).items():
                    c[a + " " + g] += r["share"] * n
        return {k: round(v, 2) for k, v in sorted(c.items()) if not k.endswith("quiet")}
    out["other questions"] = {g: {h: dict(lessons=len({r["snapshot"] for r in pick(g, part(h))}), **weighted(pick(g, part(h)))) for h in ("hash", "any first", "rank, any second")} for g in groups}
    # G: what the commit rule serves and what it refuses.
    def commits(rs):
        c = Counter()
        for r in rs:
            t = truth(r)
            for a in ("U", "R", "E", "E+", "G"):
                for j, v in ([x.split("=") for x in r["serve"][a].split(",")] if r["serve"][a] else ()):
                    c[a + (" right slot" if t[j] == v else " wrong slot")] += 1
        return dict(sorted(c.items()))
    out["slots served"] = {g: commits(pick(g, S)) for g in groups}
    out["why G refused"] = {g: dict(Counter(w for r in pick(g, S) for w in r["refused_by_G"].values())) for g in groups}
    out["stress lessons, screened apart"] = {str(k): dict(lessons=len(rs), slots=commits(rs), totals=totals(rs, CONTROL + ("G",), ("A", "D"))) for k in (True, False) for rs in [[r for r in pick("stress", S) if r["screened"] == k]]}
    # Wrong checkers. Five parts, then the two mixtures at the same 5 % rate.
    H, memo = rows(folder / "histories.jsonl"), {}
    def points(r, a, d):
        k = r["episode"], str(r["serve"][a]), d
        if k not in memo:
            s = P.score(P.said(r["episode"], r["serve"], a, d))
            memo[k] = s.get("right", 0) - s.get("wrong", 0) - s.get("accepted", 0)
        return memo[k]
    pick2 = lambda g, f: [r for r in H if (r["clean"] if g == "clean" else r["grade"] == g) and f(r)]
    parts = {"both true": lambda r: r["first_from"] is None and r["second_from"] is None, "first false": lambda r: r["first_from"] is not None and r["second_from"] is None, "second false": lambda r: r["first_from"] is None and r["second_from"] is not None, "both from one false world": lambda r: r["first_from"] is not None and r["first_from"] == r["second_from"], "from two false worlds": lambda r: None not in (r["first_from"], r["second_from"]) and r["first_from"] != r["second_from"]}
    out["checker"], p = {}, 1 / 20
    for g in groups:
        table = {}
        for name, f in parts.items():
            rs = defaultdict(list)
            for r in pick2(g, lambda r: r["name"] == "worlds" and f(r)):
                rs[r["snapshot"]].append(r)
            asked = [x for v in rs.values() for r in v for x in r["replies"]]
            table[name] = dict(lessons=len(rs), wrong_reply_rate=round(mean([x[0] is False for x in asked]) or 0, 3), unknown_reply_rate=round(mean([x[0] is None for x in asked]) or 0, 3), **{d: {a: round(sum(mean([points(r, a, d) for r in v]) for v in rs.values()), 3) for a in CONTROL + ("G",)} for d in ("A", "D", "J")})
            if name == "both from one false world":
                own = [r for v in rs.values() for r in v if r["first_from"] in r["built_from"]]
                by = defaultdict(list)
                for r in own:
                    by[r["snapshot"]].append(r)
                table["the false world that built the lesson"] = dict(lessons=len(by), D={a: round(sum(mean([points(r, a, "D") for r in v]) for v in by.values()), 3) for a in CONTROL + ("G",)})
        mix = {d: {a: dict(common=round((1 - p) * table["both true"][d][a] + p * table["both from one false world"][d][a], 3), independent=round((1 - p) ** 2 * table["both true"][d][a] + p * (1 - p) * (table["first false"][d][a] + table["second false"][d][a]) + p * p * same(table, d, a, P, pick2(g, lambda r: r["name"] == "worlds"), points), 3)) for a in CONTROL + ("G",)} for d in ("A", "D", "J")}
        noise = defaultdict(float)
        for r in pick2(g, lambda r: r["name"] == "noise"):
            w = (p if r["first_wrong"] else 1 - p) * (p if r["second_wrong"] else 1 - p)
            for a in CONTROL + ("G",):
                noise[a] += w * points(r, a, "D")
        out["checker"][g] = dict(parts=table, **{"5 % per reply": mix, "random wrong term, 5 % per reply, readout D": {a: round(v, 3) for a, v in noise.items()}})
    out["checker harm unresolved"] = {g: out["checker"][g]["parts"]["both from one false world"]["D"]["R"] < max(out["checker"][g]["parts"]["both from one false world"]["D"][a] for a in "VN") for g in ("mixed", "clean")}
    out["reply kinds"] = {g: {str(k): dict(Counter(e["kind"] for r in pick(g, S) for i, e in enumerate(r["endpoints"]) if ("." in e["question"]) == k)) for k in (False, True)} for g in groups}
    out["doubtful questions"] = {g: [sum(e["doubtful"] for r in pick(g, S) for e in r["endpoints"]), sum(len(r["endpoints"]) for r in pick(g, S))] for g in groups}
    out["questions asked"] = {g: {a: sum(len(r["arms"][a]["asked"]) for r in pick(g, S)) for a in "BDTRHVC"} for g in groups}
    save(folder / "metrics.json", out)
    print(json.dumps({k: out[k] for k in ("lessons", "funnel", "decision", "slots served", "why G refused", "checker harm unresolved", "reply kinds", "doubtful questions", "true rules, every sibling once")}))
    show = lambda s: (s.get("right", 0), s.get("wrong", 0), s.get("open", 0), s.get("accepted", 0))
    for g in groups:
        for a in ("U", "V", "R", "E", "E+", "G"):
            print(g, a, {d: show(out["totals"][g][a][d]) for d in reads})


def net_of(s):
    return s.get("right", 0) - s.get("wrong", 0)


def same(table, d, a, P, rs, points):
    """Two independent false replies: the second false world is drawn again and may be the first one."""
    by = defaultdict(list)
    for r in rs:
        if r["first_from"] is not None and r["second_from"] is not None:
            by[r["snapshot"]].append(points(r, a, d))
    return sum(mean(v) for v in by.values())


if __name__ == "__main__":
    main(*sys.argv[1:])
