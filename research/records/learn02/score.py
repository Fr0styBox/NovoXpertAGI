"""Count saved results against gold and apply the rules of PREREG.md. Runs no reader and learns nothing.

  python -B score.py [--root DIR]       writes scores.json and prints the tables
"""
import argparse, itertools, random
from collections import Counter
from statistics import mean
from common import *
from learn import ORDERS, change

# LEARN01's thresholds, unchanged.
SUPPORT, SUPPORT_RULE, RULES_NEEDED, FAIL = 0.75, 0.60, 3, 0.40
MAX_LOST, MAX_NEW_WRONG = 0.01, 0.05
MAX_PERMUTED = 0.15                             # mean admission rate over 200 permutations and the four rules
ALPHA, BOOT = 0.05, 2000
FIRST, REST = ("ergt_identity", "ergt_identity_noedge"), (("ergt_identity", "arm_b"), ("ergt_identity", "arm_a_s3"),
                                                            ("ergt", "ergt_identity_noedge"), ("ergt", "arm_b"))
SHOWN = ("two", "one", "strict_two", "strict_one", "permuted_two", "permuted_one", "question", "frequency", "told", "none")


def ratio(part, whole):
    """Zero when there is nothing to divide by. A verdict on an empty panel is refused separately."""
    return part / whole if whole else 0


def tally(cell, lesson, gold, rule, scored):
    """What one lesson changes on all scored stories of one cell."""
    row = Counter(all=len(scored), n=0)
    after = cell["lessons"][name(lesson)]["after"] if lesson else {}
    for s in scored:
        row["n"] += rule in gold[s]["need"]
        what = change(cell["before"][s], after[s], gold[s]["target"]) if s in after else ""
        row["gained"] += what == "gained" and rule in gold[s]["need"]
        row["gained elsewhere"] += what == "gained" and rule not in gold[s]["need"]
        row["lost"] += "lost" in what
        row["new wrong"] += "wrong" in what
        row["wrong on traps"] += "wrong" in what and "trap_for" in gold[s]
    return dict(row)


def verdict(rows):
    """rows: {rule: tally}. A rule that was not learned counts with no gain."""
    won, n, lost, wrong, total = (sum(r.get(k, 0) for r in rows.values()) for k in ("gained", "n", "lost", "new wrong", "all"))
    share, good = ratio(won, n), sum(ratio(r["gained"], r["n"]) >= SUPPORT_RULE for r in rows.values())
    harm = ratio(lost, total) > MAX_LOST or ratio(wrong, total) > MAX_NEW_WRONG
    word = "not applicable: no decision needs a rule" if not n else "not supported" if share < FAIL or won <= lost else \
        "supported" if share >= SUPPORT and good >= RULES_NEEDED and not harm else "partial"
    return dict(verdict=word, gained=won, n=n, share=round(share, 3), rules_at_or_above=good, lost=lost, new_wrong=wrong, decisions=total)


def expected_gain(cell, gold, rule, scored, arm="two"):
    """{story: share of the donor orders after which this needing decision is gained}"""
    orders, need = cell["orders"][arm], [s for s in scored if rule in gold[s]["need"]]
    out = dict.fromkeys(need, 0)
    for lesson, times in orders.items():
        after = cell["lessons"][lesson]["after"] if lesson != "nothing" else {}
        for s in need:
            out[s] += times * (s in after and change(cell["before"][s], after[s], gold[s]["target"]) == "gained")
    return {s: ratio(v, sum(orders.values())) for s, v in out.items()}


def permutation(a, b):
    """Exact two-sided test on the means. The unit is one trained checkpoint, not a decision or a story."""
    both, seen = a + b, abs(mean(a) - mean(b))
    every = [abs(mean(both[i] for i in pick) - mean(both[i] for i in range(len(both)) if i not in pick))
             for pick in itertools.combinations(range(len(both)), len(a))]
    return sum(d >= seen - 1e-12 for d in every) / len(every)


def compare(gain, a, b, rules):
    """gain: {tag: {rule: {story: expected gain}}}. Rules count equally, stories equally within a rule."""
    rules = [r for r in rules if all(gain[f"{x}-{s}"][r] for x in (a, b) for s in SEEDS)]
    if not rules:
        return dict(readers=[a, b], verdict="not applicable: no decision needs a rule")
    level = lambda tag: mean(mean(gain[tag][r].values()) for r in rules)
    first, second = ([level(f"{x}-{s}") for s in SEEDS] for x in (a, b))
    rng, boot = random.Random(72225007), []
    for _ in range(BOOT):                     # Seeds and stories are drawn again, the same stories for both readers.
        seeds, parts = [rng.choice(SEEDS) for _ in SEEDS], []
        for r in rules:
            stories = list(gain[f"{a}-{SEEDS[0]}"][r])
            drawn = [rng.choice(stories) for _ in stories]
            parts.append(mean(gain[f"{a}-{s}"][r][x] - gain[f"{b}-{s}"][r][x] for s in seeds for x in drawn))
        boot.append(mean(parts))
    boot.sort()
    d, p = mean(first) - mean(second), permutation(first, second)
    return dict(readers=[a, b], levels=[[round(x, 3) for x in first], [round(x, 3) for x in second]], difference=round(d, 3), p=round(p, 4),
                verdict="better" if d > 0 and p < ALPHA else "worse" if d < 0 and p < ALPHA else "no difference shown",
                interval_95=[round(boot[int(BOOT * q)], 3) for q in (0.025, 0.975)],
                by_rule={r: round(mean(mean(gain[f"{a}-{s}"][r].values()) - mean(gain[f"{b}-{s}"][r].values()) for s in SEEDS), 3) for r in rules})


def reading(root, tag, items, gold):
    got, out = load(root / "readings" / (tag + ".json")), Counter()
    for i in items:
        want, have = {tuple(e) for e in gold[i["id"]]["edges"]}, {tuple(e) for e in got[i["id"]]}
        out.update({"stories": 1, "exact": want == have, "gold": len(want), "found": len(want & have), "false": len(have - want)})
    return {k: int(v) for k, v in out.items()}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=str(HERE / "main"))
    root = Path(p.parse_args().root).resolve()
    manifest, get = check_frozen(root), lambda f: load(root / "data" / f)
    items, gold, data = get("items.json"), get("gold.json"), get("rules.json")
    scored, rules = [i["id"] for i in items if i["group"] == "scored"], data["primary"]
    other = [name(w) for w in data["withheld"] if name(w) not in rules]
    tags = (GOLD, *TAGS)
    cells = {t: {name(w): load(root / "cells" / t / (name(w) + ".json")) for w in data["withheld"]} for t in tags}
    result = dict(stub=manifest["stub"], tags={}, readers=[])
    kind = lambda c, l: "none" if not l else "right" if l == c["truth"] else "wrong"
    for t in tags:
        out = result["tags"][t] = dict(reading=None if t == GOLD else reading(root, t, items, gold), arms={})
        for arm in SHOWN:
            rows = {r: dict(tally(c, c["arms"][arm]["lesson"], gold, r, scored), lesson=c["arms"][arm]["lesson"], end=c["arms"][arm].get("end"),
                            admitted=kind(c, c["arms"][arm]["lesson"]), answers=c["arms"][arm]["answers"]) for r, c in cells[t].items()}
            main4 = {r: rows[r] for r in rules}
            out["arms"][arm] = dict(verdict(main4), rows=rows, admitted=dict(Counter(r["admitted"] for r in main4.values())))
        out["orders"] = {a: {r: dict(sum((Counter({kind(c, None if l == "nothing" else l.split("+")): n}) for l, n in c["orders"][a].items()), Counter()))
                             for r, c in cells[t].items()} for a in ("two", "one", "permuted_two")}
    gain = {t: {r: expected_gain(c, gold, r, scored) for r, c in cells[t].items()} for t in tags}
    result["readers"] = [dict(compare(gain, *pair, rules), role="primary" if pair == FIRST else "secondary, not corrected") for pair in (FIRST, *REST) if set(pair) <= set(READERS)]
    result["bank"] = {name(l): c["lessons"][name(l)]["bank"] | dict(truth=c["lessons"][name(c["truth"])]["bank"]["changes"])
                      for t in tags for c in cells[t].values() for a in SHOWN if (l := c["arms"][a]["lesson"])}

    served, ceiling = result["tags"][SERVED]["arms"], result["tags"][GOLD]["arms"]
    rate = {t: sum(n for r in rules for k, n in result["tags"][t]["orders"]["permuted_two"][r].items() if k != "none") / (ORDERS * len(rules)) for t in (SERVED, GOLD)}
    control = {t: rate[t] <= MAX_PERMUTED for t in rate}
    new = {t: {r: [s for s in scored if r in gold[s]["need"] and not gold[s]["seen_in"]] for r in rules} for t in (SERVED, GOLD)}
    result["unseen sequences"] = {t: {r: [sum(s in (c := cells[t][r])["lessons"].get(name(c["arms"]["two"]["lesson"] or ["-"]), {}).get("after", {}) and
        change(c["before"][s], c["lessons"][name(c["arms"]["two"]["lesson"])]["after"][s], gold[s]["target"]) == "gained" for s in those), len(those)]
        for r, those in new[t].items()} for t in new}
    same = []
    for r in cells[SERVED]:                   # The journal against the plain list: rule, answers spent, decisions.
        j, c = load(root / "journal" / (r + ".json")), cells[SERVED][r]
        lesson = c["arms"]["two"]["lesson"]
        after = {**c["before"], **(c["lessons"][name(lesson)]["after"] if lesson else {})}
        same += [r + ": " + what for what, bad in (("rule", j["lesson"] != lesson), ("answers", j["answers"] != c["arms"]["two"]["answers"]),
                 ("before", any(c["before"][s] != a for s, a in j["before"].items())), ("after", any(after[s] != a for s, a in j["after"].items()))) if bad]
    result["verdicts"] = dict(
        identification={k: v for k, v in served["two"].items() if k != "rows"},
        control="passed" if control[SERVED] else "FAILED: no identification claim", control_by_arm=control, permuted_admission_rate={t: round(x, 4) for t, x in rate.items()}, unseen_sequences_gained=result["unseen sequences"],
        harm=dict(verdict="a wrong rule was admitted" if served["two"]["admitted"].get("wrong") else "no wrong rule in the registered order",
                  gold_arm_wrong=ceiling["two"]["admitted"].get("wrong", 0), wrong_on_traps=sum(r["wrong on traps"] for r in served["two"]["rows"].values()),
                  wrong_share_of_orders=round(ratio(sum(result["tags"][SERVED]["orders"]["two"][r].get("wrong", 0) for r in rules), ORDERS * len(rules)), 3)),
        journal="equal to the plain list" if not same else same, edges_matter=result["readers"][0]["verdict"])
    save(root / "scores.json", result)

    print("STUB READERS. These numbers say nothing about ERGT." if manifest["stub"] else "Real readers.")
    for t in tags:
        out = result["tags"][t]
        print("\n==", t, out["reading"] or "gold relations")
        for arm in SHOWN if t in (GOLD, SERVED) else ("two", "one", "permuted_two", "told"):
            a = out["arms"][arm]
            print(f"  {arm:13} {a['verdict']:13} gained {a['gained']:3}/{a['n']} lost {a['lost']} new wrong {a['new_wrong']}/{a['decisions']} admitted {a['admitted']}"
                  + (" answers " + str([r["answers"] for r in a["rows"].values()]) if arm not in ("told", "none") else ""))
        print("  over other orders, two donors:", {r: v for r, v in out["orders"]["two"].items()})
        print("  permuted in other orders:", {r: v for r, v in out["orders"]["permuted_two"].items()})
        for r in other:
            x = out["arms"]["two"]["rows"][r]
            print(f"  separately, {r}: {x['admitted']}, gained {x['gained']}/{x['n']}, answers {x['answers']}")
    print("\nadmitted rules against the generator's trees")
    for l, b in result["bank"].items():
        print(" ", l, {k: v for k, v in b.items()})
    print("\nreaders")
    for c in result["readers"]:
        print(" ", c)
    print("\nverdicts")
    for k, v in result["verdicts"].items():
        print(" ", k, v)


if __name__ == "__main__":
    main()
