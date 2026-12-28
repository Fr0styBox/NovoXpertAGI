"""Scoring after the lock. The only file that opens future.json. python -B score13.py"""
from act13 import *

FIELDS = ("q1", "q2", "q3", "future", "wrong1", "open1", "wrong_future", "open_future", "pairs", "false", "missing", "lost", "exact", "fill1")


class Judge:
    def __init__(self, S, gold, future, fill=True):
        self.S, self.gold, self.future, self.fill, self.memo = S, gold, future, fill, {}

    def look(self, i, graph, veto):
        """One locked state: three separate answers and the checked graph, counted without any filled link."""
        if (i, graph, veto) not in self.memo:
            s, f, gold = self.S[i], self.future[i], self.gold[i]
            ans = [s.ask(graph, veto, tuple(q), self.fill) for q in (s.query, *f["queries"])]
            st = ["correct" if a[0] == t else "open" if a[0] is None else "wrong" for a, t in zip(ans, f["answers"])]
            mine, true = {e[:2]: e[2] for e in graph}, {e[:2]: e[2] for e in gold}
            pairs = sum(mine.get(p) != true.get(p) for p in set(mine) | set(true))
            row = dict(states=st, answers=[a[0] for a in ans], filled=[a[2] for a in ans], q1=st[0] == "correct", q2=st[1] == "correct", q3=st[2] == "correct",
                       future=(st[1:].count("correct")) / 2, wrong1=st[0] == "wrong", open1=st[0] == "open", wrong_future=st[1:].count("wrong") / 2, open_future=st[1:].count("open") / 2,
                       pairs=pairs, false=len(graph - gold), missing=len(gold - graph), lost=len((s.C & gold) - graph), exact=pairs == 0, fill1=ans[0][2] and ans[0][0] is not None)
            self.memo[i, graph, veto] = {**row, **{x: float(row[x]) for x in FIELDS}}
        return self.memo[i, graph, veto]


def mean(x):
    x = list(x)
    return sum(x) / len(x)


def short(x):
    return round(x, 3)


def main(folder=HERE, sealed=SEALED):
    S, lock, F = panel(folder), load(folder / "locked.json"), load(folder / "lists.json")
    logs = lock["logs"]
    if digest(logs) != lock["digest"] or snapshot(S, logs) != lock["snapshots"]:
        raise SystemExit("The locked states changed")
    gold, future = Checker(S, sealed).gold, load(sealed / "future.json")
    judge, plain = Judge(S, gold, future), Judge(S, gold, future, False)
    zero = {i: s.state({}) for i, s in S.items()}
    base, bare = {i: judge.look(i, *z) for i, z in zero.items()}, {i: plain.look(i, *z) for i, z in zero.items()}
    ids = {"4": [i for i, s in S.items() if s.k == 4], "8": [i for i, s in S.items() if s.k == 8], "all": list(S)}
    runs = {}                                                                    # condition -> replica -> {4: log, 8: log}
    for name, log in logs.items():
        arm, rate, r, k = name.split("|")
        runs.setdefault(f"{arm}|{rate}", {}).setdefault(int(r), {})[k] = log

    def states(cond, q, judge, base):
        out = {}
        for r, both in sorted(runs[cond].items()):
            rows = dict(base)
            for log in both.values():
                for i, rep in final(S, log, q).items():
                    rows[i] = judge.look(i, *S[i].state(rep))
            out[r] = rows
        return out

    grid = {(c, q): states(c, q, judge, base) for c in runs for q in QS[1:]}
    grid |= {(c + "|plain", q): states(c, q, plain, bare) for c in runs if c.split("|")[0] in ("H", "T") for q in QS[1:]}

    def table(rows):
        """Per stratum: mean over replicas of the stratum's total, and its smallest and largest replica."""
        out = {}
        for h, mine in ids.items():
            t = {f: [sum(rows[r][i][f] for i in mine) for r in rows] for f in FIELDS}
            out[h] = {f: short(mean(v)) for f, v in t.items()} | {f"{f}_range": [short(min(v)), short(max(v))] for f, v in t.items() if len(v) > 1 and f in ("q1", "future", "wrong1", "pairs")}
        return out

    def contrast(a, b):
        out = {}
        for h, mine in ids.items():
            o = {}
            for f in FIELDS:
                d = {i: mean(a[r][i][f] - b[r][i][f] for r in a) for i in mine}
                o[f] = short(sum(d.values()))
                if f in ("q1", "future", "pairs", "wrong1"):
                    o[f + "_stories"] = [sum(x > 0 for x in d.values()), sum(x < 0 for x in d.values())]
                    o[f + "_by_replica"] = [short(sum(a[r][i][f] - b[r][i][f] for i in mine)) for r in a]
            for n, name in enumerate(("q1", "q2", "q3")):
                m = Counter()
                for r in a:
                    for i in mine:
                        x, y = b[r][i], a[r][i]
                        if x["answers"][n] != y["answers"][n]:
                            m[f"{x['states'][n]} to {y['states'][n]}"] += 1 / len(a)
                o["moves_" + name] = {x: short(v) for x, v in sorted(m.items())}
            out[h] = o
        return out

    def every(rows, like):
        return {r: rows for r in like}

    report = dict(Q0=dict(view=table({0: base}), plain=table({0: bare}), view_minus_plain=contrast({0: base}, {0: bare})), arms={}, against_Q0={}, pairs={}, costs={}, different_checks={})
    for (c, q), rows in grid.items():
        report["arms"][f"{c} Q{q}"] = table(rows)
        report["against_Q0"][f"{c} Q{q}"] = contrast(rows, every(bare if c.endswith("plain") else base, rows))
    # Contrasts at equal charge, same replica.
    pairs = [(a, b, "") for a, b in (("T", "H"), ("T", "W"), ("W", "H"), ("Mix", "T"), ("Mix", "H"), ("T2", "T"), ("D", "T"), ("D", "T2"), ("D", "H"), ("S", "T"), ("P", "S"))]
    pairs += [("T", "H", "|plain")] + [(f"{a} shared {x}", b, "") for a in ("T2", "D") for x in ("known", "hidden") for b in ("T", a)]

    def asked(c, r, k, q):
        return {x["uid"] for x in runs[c][r][k] if x["start"] <= q}

    for a, b, tail in pairs:
        for rate in ("0", "0.05", "0.1"):
            x, y = f"{a}|{rate}", f"{b}|{rate}"
            if x not in runs or y not in runs:
                continue
            for q in QS[1:]:
                report["pairs"][f"{a}-{b}{tail} {rate} Q{q}"] = contrast(grid[x + tail, q], grid[y + tail, q])
                report["different_checks"][f"{a}-{b} {rate} Q{q}"] = {k: short(mean(len(asked(x, r, k, q) - asked(y, r, k, q)) for r in runs[x])) for k in ("4", "8")}
    # What was bought.
    true = {}
    for c, reps in runs.items():
        for q in QS[1:]:
            for k in ("4", "8"):
                n = Counter()
                for r, both in reps.items():
                    for x in both[k]:
                        if x["start"] > q:
                            continue
                        g = frozenset(map(tuple, x["group"])) if x["proposal"] else S[x["story"]].groups[x["uid"]]
                        t, done = g <= gold[x["story"]], x["end"] <= q
                        n["claims"] += 1
                        n["route " + x["route"]] += 1
                        n[f"tier {x['rank']}"] += 1
                        n["proposals"] += x["proposal"]
                        n["first reply false YES"] += x["reply"] and not t
                        n["first reply false NO"] += t and not x["reply"]
                        n["NO"] += not x["reply"]
                        n["YES"] += x["reply"]
                        n["second checks"] += "second" in x and done
                        state = x["outcome"] if done else "pending"
                        n[state] += 1
                        if done and x["applied"] is not None:
                            n["applied, right"] += x["applied"] == t
                            n["applied, false NO"] += t and not x["applied"]
                            n["applied, false YES"] += x["applied"] and not t
                        elif not t:
                            n["defect found but not applied"] += not x["reply"]
                        n["charge"] += min(x["end"], q) - x["start"] + 1
                    n["stories"] += len({x["story"] for x in both[k] if x["start"] <= q})
                report["costs"][f"{c} Q{q} {k}"] = {a: short(v / len(reps)) for a, v in sorted(n.items())}
    # Did the evidence bought for Q1 also reach a hidden question?
    report["transfer"], report["examples"] = {}, []
    for c in runs:
        n, q = Counter(), max(QS)
        for r, rows in grid[c, q].items():
            for i, x in rows.items():
                b = base[i]
                now, later = x["answers"][0] != b["answers"][0], [x["answers"][m] != b["answers"][m] for m in (1, 2)]
                n["stories with a changed Q1"] += now
                n["changed Q1 and a changed hidden answer"] += now and any(later)
                n["only a hidden answer changed"] += any(later) and not now
                n["hidden answers repaired"] += sum(l and x["states"][m] == "correct" for m, l in zip((1, 2), later))
                n["hidden answers damaged"] += sum(l and b["states"][m] == "correct" for m, l in zip((1, 2), later))
                if c in ("T|0", "T|0.05") and any(later) and now:
                    report["examples"].append(dict(run=c, replica=r, story=i, before=b["states"], after=x["states"], lengths=future[i]["lengths"]))
        report["transfer"][c] = {a: short(v / len(runs[c])) for a, v in n.items()}
    # Where the two second-check rules spend, and where T beats W: stories with or without an answer at Q0.
    report["second_checks"] = {}
    for rate in ("0", "0.05", "0.1"):
        n = Counter()
        for r in runs[f"T2|{rate}"]:
            a, b = ({(x["uid"]) for k in ("4", "8") for x in runs[f"{c}|{rate}"][r][k] if "second" in x} for c in ("T2", "D"))
            n["T2"] += len(a); n["D"] += len(b); n["both"] += len(a & b)
        report["second_checks"][rate] = {x: short(v / len(runs[f"T2|{rate}"])) for x, v in n.items()}
    report["T_minus_W_by_Q0"] = {f"{rate} Q{q}": {st: short(sum(mean(grid[f"T|{rate}", q][r][i]["q1"] - grid[f"W|{rate}", q][r][i]["q1"] for r in grid[f"T|{rate}", q]) for i in S if base[i]["states"][0] == st))
                                                      for st in ("correct", "wrong", "open")} for rate in ("0", "0.05", "0.1") for q in QS[1:]}
    # Exposure: priority claims with a wrong first reply, stories whose hidden answers any arm ever changed, P proposals on a hidden pair.
    report["exposure"] = dict(
        wrong_replies_on_priority={f"T|{rate}/{k}": len({(r, x["uid"]) for r in runs[f"T|{rate}"] for x in runs[f"T|{rate}"][r][k] if x["rank"] > 0 and x["reply"] != (S[x["story"]].groups[x["uid"]] <= gold[x["story"]])}) for rate in ("0.05", "0.1") for k in ("4", "8")},
        hidden_not_correct_at_Q0={k: sum(base[i]["states"][m] != "correct" for i in ids[k] for m in (1, 2)) for k in ("4", "8")},
        hidden_changed_by_a_clean_check={k: len({i for a in ("H", "W", "T", "Mix") for i in ids[k] if grid[f"{a}|0", max(QS)][0][i]["answers"][1:] != base[i]["answers"][1:]}) for k in ("4", "8")},
        P_proposals_on_a_hidden_pair={c: short(mean(sum(frozenset(x["group"][0][:2]) in [frozenset(p) for p in future[x["story"]]["queries"]] for k in ("4", "8") for x in both[k] if x["proposal"]) for both in runs[c].values())) for c in runs if c.startswith("P|")})
    report["hidden_by_length"] = {}
    for c in ("Q0", "H|0.05", "T|0.05", "Mix|0.05"):
        rows, n = {0: base} if c == "Q0" else grid[c, max(QS)], Counter()
        for x in rows.values():
            for i in x:
                for m in (1, 2):
                    n[f"length {future[i]['lengths'][m]}: {x[i]['states'][m]}"] += 1 / len(rows)
        report["hidden_by_length"][c] = {a: short(v) for a, v in sorted(n.items())}
    # The planner sees replies only: the same tape gives the same log with no sealed file.
    home, same = {u: i for i, s in S.items() for u in s.claims}, {}
    F["now"] = {k: {u: F["tiers"][u] for u in F["orders"][f"H/{k}"]} for k in (4, 8)}
    for a in STATIC + LOOPS:
        for k in (4, 8):
            tape = {(x["uid"], ch): x[f] for x in logs[f"{a}|0.05|0|{k}"] for ch, f in (("A", "reply"), ("B", "second")) if f in x}
            play = lambda i, u, g, ch: tape[u, ch]
            log = loop(S, F, k, a, play) if a in LOOPS else static(S, home, F, k, a, play)
            same[f"{a}/{k}"] = digest(log) == digest(logs[f"{a}|0.05|0|{k}"])
    report["same_plan_from_the_replies_alone"] = same
    save(folder / "scores.json", report)
    return report


def show(r):
    print("Q0", {h: {f: x[f] for f in ("q1", "q2", "q3", "wrong1", "open1", "pairs")} for h, x in r["Q0"]["view"].items()}, "plain", r["Q0"]["plain"]["all"]["q1"])
    for c, x in r["arms"].items():
        a = x["all"]
        print(f"{c:28} Q1 {a['q1']:<8} wrong {a['wrong1']:<6} open {a['open1']:<6} future {a['future']:<8} wrong {a['wrong_future']:<6} pairs {a['pairs']:<7} false {a['false']:<7} lost {a['lost']:<6} exact {a['exact']}")
    for p, x in r["pairs"].items():
        if "Q25" in p:
            a = x["all"]
            print(f"{p:34} Q1 {a['q1']:<7} {a['q1_stories']} future {a['future']:<7} {a['future_stories']} wrong {a['wrong1']:<6} pairs {a['pairs']:<7} different", r["different_checks"].get(p.replace("|plain", "")))
    for a in ("same_plan_from_the_replies_alone", "exposure", "second_checks", "T_minus_W_by_Q0"):
        print(a, r[a])


if __name__ == "__main__":
    with ledger("score"):
        r = main()
    show(r)
