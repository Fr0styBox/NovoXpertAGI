"""Checker replies and scoring. The only file that opens the panel's labels. python -B score12.py"""
from common12 import *
from lists12 import ARMS, panel
from collections import Counter
from math import comb


def sign(g, l):
    n = g + l
    return 1.0 if not n else round(min(1.0, 2 * sum(comb(n, i) for i in range(min(g, l) + 1)) / 2 ** n), 5)


class Truth:
    def __init__(self, s, label):
        self.edges = frozenset((s.names.index(a), s.names.index(b), w) for a, w, b in label["edges"])
        self.target = label["target"]

    def state(self, answer):
        return "correct" if answer == self.target else "open" if answer is None else "wrong"

    def wrong_pairs(self, graph):
        mine, gold = {e[:2]: e[2] for e in graph}, {e[:2]: e[2] for e in self.edges}
        return sum(mine.get(p) != gold.get(p) for p in set(mine) | set(gold))


def look(s, truth, graph):
    out = s.solve(graph)
    return dict(answer=out["answer"], status=out["status"], state=truth.state(out["answer"]), pairs=truth.wrong_pairs(graph),
                false=len(graph - truth.edges), missing=len(truth.edges - graph), lost=len((s.C & truth.edges) - graph))


def total(rows):
    c = Counter(r["state"] for r in rows)
    return dict(correct=c["correct"], wrong=c["wrong"], open=c["open"], wrong_pairs=sum(r["pairs"] for r in rows), false=sum(r["false"] for r in rows), missing=sum(r["missing"] for r in rows),
                true_links_lost=sum(r["lost"] for r in rows), exact_graphs=sum(r["pairs"] == 0 for r in rows))


def versus(a, b):
    moves = Counter(f"{b[i]['state']} to {a[i]['state']}" for i in a if a[i]["state"] != b[i]["state"])
    gain, loss = sum(a[i]["state"] == "correct" != b[i]["state"] for i in a), sum(b[i]["state"] == "correct" != a[i]["state"] for i in a)
    up, down = sum(a[i]["pairs"] < b[i]["pairs"] for i in a), sum(a[i]["pairs"] > b[i]["pairs"] for i in a)
    return dict(answers_gained=gain, answers_lost=loss, p_answers=sign(gain, loss), pairs_better=up, pairs_worse=down, p_pairs=sign(up, down), moves=dict(moves),
                new_wrong=sum(a[i]["state"] == "wrong" and (b[i]["state"] != "wrong" or a[i]["answer"] != b[i]["answer"]) for i in a))


def main():
    frozen, everything, labels = load(HERE / "lists.json"), panel(), load(SEALED / "labels.json")
    if digest(frozen["lists"]) != frozen["digest"]:
        raise SystemExit("The lists changed")
    base, after = {s.id: s for s, _, _ in everything}, {a.id: a for _, a, _ in everything}
    truth = {i: Truth(s, labels[i]) for i, s in base.items()}
    where = {u: i for i, s in base.items() for u in s.claims}, {u: i for i, s in after.items() for u in s.claims}
    ask = lambda i, group: group <= truth[i].edges
    logs, seconds = {}, {}
    for k in (4, 8):
        for arm in ARMS:
            pool, home = (after, where[1]) if arm == "A" else (base, where[0])
            logs[f"{arm}/{k}"] = [dict(story=home[u], group=sorted(map(list, pool[home[u]].groups[u])), proposal=False, reply=ask(home[u], pool[home[u]].groups[u]),
                                       rank=frozen["tiers"][home[u]].get(u) if arm != "A" else None) for u in frozen["lists"][f"{arm}/{k}"]]
        for arm in ("S", "P"):
            t0 = time.time()
            here = [s for s in base.values() if s.k == k]
            logs[f"{arm}/{k}"] = Walk(here, arm == "P", frozen["tiers"]).run(max(QS), ask)
            seconds[f"{arm}/{k}"] = round(time.time() - t0, 1)
    save(HERE / "asked.json", logs)
    names, result = (*ARMS, "S", "P"), {}
    for arm in names:
        pool = after if arm == "A" else base
        for q in range(max(QS) + 1):
            replies = {i: {} for i in pool}
            for k in (4, 8):
                for x in logs[f"{arm}/{k}"][:q]:
                    replies[x["story"]][frozenset(map(tuple, x["group"]))] = x["reply"]
            if q in QS or arm in ("H", "T", "S", "P", "M", "B"):
                result[arm, q] = {i: look(s, truth[i], s.apply(replies[i])) for i, s in pool.items()}
    C = {i: look(s, truth[i], s.C) for i, s in base.items()}
    only = lambda rows, k: {i: r for i, r in rows.items() if not k or base[i].k == k}
    report = dict(C={str(k or "all"): total(only(C, k).values()) for k in (0, 4, 8)}, arms={}, pairs={}, curve={}, asked={}, solver_seconds=seconds)
    for arm in names:
        for q in QS:
            for k in (0, 4, 8):
                r = only(result[arm, q], k)
                report["arms"][f"{arm} Q{q} {k or 'all'}"] = {**total(r.values()), "against_C": versus(r, only(C, k))}
        for k in (4, 8):
            log = logs[f"{arm}/{k}"]
            report["asked"][f"{arm}/{k}"] = {q: dict(refuted=sum(not x["reply"] for x in log[:q]), confirmed=sum(x["reply"] for x in log[:q]), proposals=sum(x["proposal"] for x in log[:q]),
                                                     by_rank={str(v): sum(x["rank"] == v for x in log[:q]) for v in sorted({x["rank"] for x in log[:q]}, key=str)}, stories=len({x["story"] for x in log[:q]})) for q in QS[1:]}
        if (arm, 1) in result:
            report["curve"][arm] = [sum(r["state"] == "correct" for r in result[arm, q].values()) for q in range(max(QS) + 1)]
    for a, b in (("T", "H"), ("B", "M"), ("A", "B"), ("H", "B"), ("H", "M"), ("L", "H"), ("L", "M"), ("L", "B"), ("S", "T"), ("P", "S"), ("T", "M"), ("P", "H"), ("P", "T")):
        for q in QS[1:]:
            for k in (0, 4, 8):
                report["pairs"][f"{a}-{b} Q{q} {k or 'all'}"] = versus(only(result[a, q], k), only(result[b, q], k))
    report["different_questions_T_H"] = {f"{k} Q{q}": len(set(frozen["lists"][f"T/{k}"][:q]) - set(frozen["lists"][f"H/{k}"][:q])) for k in (4, 8) for q in QS[1:]}
    # The invisible errors: false emissions of C that no inverse alert marks.
    hidden = {(i, e) for i, s in base.items() for u, c in s.claims.items() if not c.inverse_alert for e in (s.groups[u] & s.C) - truth[i].edges}
    cue = {(i, e) for i, s in base.items() for u, c in s.claims.items() if not c.inverse_alert and c.no_text_support for e in s.groups[u] & s.C}
    report["hidden_false"] = dict(total=len(hidden), marked_by_cue=len(hidden & cue), cue_on_unflagged=len(cue), checked_by={
        arm: sum((x["story"], tuple(e)) in hidden for k in (4, 8) for x in logs[f"{arm}/{k}"] for e in x["group"]) for arm in names if arm != "A"})
    # Attribution at the largest budget: one check alone, and the same check withdrawn.
    report["attribution"] = {}
    for arm in ("H", "T", "S", "P"):
        c, n = Counter(), max(QS)
        for i, r in result[arm, n].items():
            if r["state"] == C[i]["state"] and r["answer"] == C[i]["answer"]:
                continue
            mine = {frozenset(map(tuple, x["group"])): x["reply"] for x in logs[f"{arm}/{base[i].k}"] if x["story"] == i}
            alone = [g for g, v in mine.items() if base[i].solve(base[i].apply({g: v}))["answer"] == r["answer"]]
            c["changed_answers"] += 1
            c["one_check_is_enough"] += bool(alone)
            c["needs_several"] += not alone
            c["back_to_C_when_withdrawn"] += base[i].solve(base[i].apply({}))["answer"] == C[i]["answer"]
            c["without_the_decisive_check_not_reached"] += bool(alone) and base[i].solve(base[i].apply({g: v for g, v in mine.items() if g not in alone}))["answer"] != r["answer"]
        report["attribution"][arm] = dict(c)
    # Which tier and which reply stand behind every changed answer against C (all replies that suffice alone).
    report["behind_answers"] = {}
    for arm in ("H", "T", "S", "P"):
        c = Counter()
        for i, r in result[arm, max(QS)].items():
            if r["state"] != C[i]["state"]:
                mine = [x for x in logs[f"{arm}/{base[i].k}"] if x["story"] == i]
                alone = [x for x in mine if look(base[i], truth[i], base[i].apply({frozenset(map(tuple, x["group"])): x["reply"]}))["answer"] == r["answer"]]
                x = alone[0] if alone else None
                tier0 = x and ("proposal" if x["proposal"] else f"tier {frozen['tiers'][i].get(base[i].uid(frozenset(map(tuple, x['group']))))}")
                c[f"{C[i]['state']} to {r['state']}: " + (f"{tier0} {'YES' if x['reply'] else 'NO'}" if x else "several")] += 1
        report["behind_answers"][arm] = dict(c)
    # T is charged for claims that an earlier YES already settled; S and P never meet them.
    entailed = {}
    for k in (4, 8):
        seen, n = {}, 0
        for x in logs[f"T/{k}"]:
            slots = seen.setdefault(x["story"], set())
            mine = {tuple(e[:2]) for e in x["group"]}
            n += mine <= slots
            if x["reply"]:
                slots |= mine
        entailed[k] = n
    report["entailed_charges_T"] = entailed
    # The same replies in the same order give the same walk; labels enter by the replies only.
    again = {}
    for k in (4, 8):
        for arm in ("S", "P"):
            tape = iter(logs[f"{arm}/{k}"])
            log = Walk([s for s in base.values() if s.k == k], arm == "P", frozen["tiers"]).run(max(QS), lambda i, g: next(tape)["reply"])
            again[f"{arm}/{k}"] = log == logs[f"{arm}/{k}"]
    report["walk_repeats_from_its_replies"] = again
    report["exposed"] = dict(S_multi_step=sum(1 for i in base if C[i]["state"] != "correct" and not any(look(base[i], truth[i], base[i].apply({g: g <= truth[i].edges}))["state"] == "correct" for g in base[i].groups.values())),
                             P_absent=sum(1 for i, t in truth.items() if C[i]["state"] != "correct" and {frozenset(e[:2]) for e in t.edges} - {frozenset(e[:2]) for e in base[i].C}))
    left = [i for i in base if result["P", max(QS)][i]["state"] != "correct"]
    report["left_after_P"] = dict(stories=len(left), pairs_wrong=sum(result["P", max(QS)][i]["pairs"] for i in left))
    report["blind_spot"] = dict(stated_pairs_absent_in_C=sum(len({frozenset(e[:2]) for e in t.edges} - {frozenset(e[:2]) for e in base[i].C}) for i, t in truth.items()))
    save(HERE / "scores.json", report)
    return report


if __name__ == "__main__":
    with ledger("replies and scoring"):
        r = main()
    print("C", r["C"])
    for a in (*ARMS, "S", "P"):
        for q in QS[1:]:
            x = r["arms"][f"{a} Q{q} all"]
            print(f"{a:7} Q{q:<3} correct {x['correct']} wrong {x['wrong']} open {x['open']} pairs {x['wrong_pairs']} false {x['false']} missing {x['missing']} lost {x['true_links_lost']} exact {x['exact_graphs']} | +{x['against_C']['answers_gained']} -{x['against_C']['answers_lost']}")
    for k in ("T-H Q25 all", "T-H Q50 all", "T-H Q50 4", "T-H Q50 8", "S-T Q50 all", "P-S Q50 all", "B-M Q50 all", "A-B Q50 all", "H-B Q50 all", "H-M Q50 all", "L-H Q50 all", "L-M Q50 all"):
        print(k, r["pairs"][k])
    for k in ("different_questions_T_H", "hidden_false", "attribution", "left_after_P", "blind_spot", "behind_answers", "entailed_charges_T", "walk_repeats_from_its_replies", "exposed", "solver_seconds"):
        print(k, r[k])
