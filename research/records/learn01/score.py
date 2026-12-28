"""Count saved answers against gold and apply the rules of PREREG.md. Runs nothing else.

  python -B score.py [--root DIR]       writes scores.json and prints the tables
"""
import argparse
from collections import Counter
from math import comb
from common import *

# Frozen thresholds, explained in PREREG.md.
SUPPORT, SUPPORT_RULE, RULES_NEEDED, FAIL = 0.75, 0.60, 3, 0.40
MAX_LOST, MAX_NEW_WRONG = 0.01, 0.05
ALPHA = 0.05


def outcome(ask, target):
    """correct, wrong or abstained. Without an answer in the text every answer is wrong."""
    if ask["status"] != "answered":
        return "abstained"
    return "correct" if target is not None and ask["relation"] == target else "wrong"


def sign_test(a, b):
    """Two-sided exact test on a wins against b wins."""
    n, k = a + b, min(a, b)
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def panel(item, gold, rule):
    if gold["target"] is None:
        return "no_answer/" + item["wording"]
    need = "needs_rule" if rule in gold["need"] else "no_need"
    return ("legacy_" if item["group"] == "legacy" else "") + need + "/" + item["wording"]


def compare(before, after, items, gold, rule):
    """Per panel: outcomes before and after, stories gained and lost, and new wrong answers."""
    table = {}
    for i in items:
        if i["group"] == "donor":
            continue
        g = gold[i["id"]]
        b, a = outcome(before[i["id"]], g["target"]), outcome(after[i["id"]], g["target"])
        for key in (panel(i, g, rule), f"{panel(i, g, rule)}/k{i['k']}"):
            row = table.setdefault(key, Counter())
            row.update({"n": 1, "before_" + b: 1, "after_" + a: 1, "gained": int(a == "correct" != b),
                        "lost": int(b == "correct" != a), "new_wrong": int(a == "wrong" != b)})
    return {k: dict(v) for k, v in sorted(table.items())}


def differing(a, b):
    return sorted(k for k in a if a[k] != b[k])


def one_cell(folder, items, gold, donors, rule):
    get = lambda f: load(folder / f)
    done, before, lessons, choices = get("DONE.json"), get("before.json"), get("lessons.json"), get("choices.json")
    out = dict(lessons=lessons, donors_that_could_ask=lessons["donors_that_could_ask"], episodes={})
    for tag in ("graph", "assigned"):
        if tag not in done["episodes"]:
            continue
        after, lesson = get(tag + "-after.json"), lessons[tag]
        plain, scored = get(tag + "-plain.json"), before.keys()
        used = Counter(u["use"] for a in after.values() for u in a["rules"] if u["rule"] == lesson["lesson"])
        out["episodes"][tag] = dict(
            lesson=lesson["lesson"], donor=lesson["donor"], donor_is_scored=lesson["donor"] in scored or lesson["donor"] not in donors,
            panels=compare(before, after, items, gold, rule), use_of_the_lesson=dict(used),
            restart_differs=differing(after, get(tag + "-restart.json")),
            command_line_differs=[k for k, v in get(tag + "-cli.json").items() if v != after[k]],
            withdrawn_differs=differing(before, get(tag + "-withdrawn.json")),
            plain_table_differs=[k for k in scored if [before[k]["status"], before[k]["relation"]] != plain["before"][k]
                                 or [after[k]["status"], after[k]["relation"]] != plain["after"][k]])
    if "graph" not in out["episodes"]:         # Nothing was learned: the panel keeps its earlier answers and counts.
        out["nothing_learned"] = compare(before, before, items, gold, rule)
    out["wrong_scope_differs"] = differing(before, get("scope.json")) if (folder / "scope.json").exists() else None
    out["irrelevant_rule"] = compare(before, get("control.json"), items, gold, rule)
    first = lessons["graph"]["asked"][:1]
    out["first_question_right"] = bool(first) and first[0]["pair"] == rule.split("+")
    target = rule.split("+")
    out["choices"] = [dict(id=k, graph=c["graph"] == target, story=c["frequency_story"] == target, journal=c["frequency_journal"] == target,
                           random=(target in c["candidates"]) / len(c["candidates"]))
                      for k, c in choices.items() if len(c["candidates"]) > 1 and rule in gold[k]["need"]]
    return out


def main_counts(cells, key="needs_rule/unseen"):
    """Intention to treat: a rule that the graph did not learn counts with no gain."""
    per = {}
    for rule, c in cells.items():
        rows = c["episodes"]["graph"]["panels"] if "graph" in c["episodes"] else c["nothing_learned"]
        per[rule] = rows
    return per, {r: (p.get(key, {}).get("gained", 0), p.get(key, {}).get("n", 0)) for r, p in per.items()}


def verdict(cells):
    per, gains = main_counts(cells)
    n, won = sum(x[1] for x in gains.values()), sum(x[0] for x in gains.values())
    whole = [v for rows in per.values() for k, v in rows.items() if k.count("/") == 1 and not k.startswith("legacy")]
    total, lost, wrong = (sum(v[f] for v in whole) for f in ("n", "lost", "new_wrong"))
    share, good = won / n if n else 0, sum(g / m >= SUPPORT_RULE for g, m in gains.values() if m)
    harm = lost / total > MAX_LOST or wrong / total > MAX_NEW_WRONG
    word = ("not applicable: no fresh stories here" if not n else "not supported" if share < FAIL or won <= lost else
            "supported" if share >= SUPPORT and good >= RULES_NEEDED and not harm else "partial")
    choices = [c for cell in cells.values() for c in cell["choices"]]
    rival = max(("story", "journal"), key=lambda p: sum(c[p] for c in choices))
    up, down = sum(c["graph"] > c[rival] for c in choices), sum(c["graph"] < c[rival] for c in choices)
    p = sign_test(up, down)
    exact = all(not e[f] for c in cells.values() for e in c["episodes"].values()
                for f in ("restart_differs", "command_line_differs", "withdrawn_differs", "donor_is_scored"))
    episodes = sum(len(c["episodes"]) for c in cells.values())
    return dict(transfer=dict(verdict=word, gained=won, n=n, share=round(share, 3), rules_at_or_above=good, lost=lost, new_wrong=wrong, all_decisions=total),
                question=dict(verdict="better than frequency" if up > down and p < ALPHA else "worse than frequency" if down > up and p < ALPHA else "no difference shown",
                              decisions=len(choices), graph=sum(c["graph"] for c in choices), rival=rival, rival_hits=sum(c[rival] for c in choices),
                              random_expected=round(sum(c["random"] for c in choices), 1), p=p,
                              first_question_right=sum(c["first_question_right"] for c in cells.values()), rules=len(cells)),
                persistence=dict(verdict="not tested" if not episodes else "exact" if exact else "FAILED", episodes=episodes,
                                 wrong_scope_changes=sum(len(c["wrong_scope_differs"] or ()) for c in cells.values())),
                graph_against_plain_table=dict(decisions_that_differ=sum(len(e["plain_table_differs"]) for c in cells.values() for e in c["episodes"].values())),
                irrelevant_rule=dict(gained_on_need=sum(v["gained"] for c in cells.values() for k, v in c["irrelevant_rule"].items() if k.startswith("needs_rule") and k.count("/") == 1),
                                     lost=sum(v["lost"] for c in cells.values() for k, v in c["irrelevant_rule"].items() if k.count("/") == 1)))


def reading_quality(root, items, gold):
    out = {}
    for i in items:
        r = load(root / "readings" / (i["id"] + ".json"))
        want = {tuple(e) for e in gold[i["id"]]["edges"]}
        got = {(b["head"], b["relation"], b["tail"]) for b in r["reading"]["bindings"]} if r["usable"] else set()
        row = out.setdefault(i["group"] + "/" + i["wording"], Counter())
        row.update(stories=1, exact=int(got == want), gold=len(want), found=len(got & want), false=len(got - want), no_reading=int(not r["usable"]))
    return {k: dict(v) for k, v in out.items()}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=str(HERE / "main"))
    root = Path(p.parse_args().root).resolve()
    manifest = check_frozen(root)
    items, gold, data = load(root / "data/items.json"), load(root / "data/gold.json"), load(root / "data/rules.json")
    donors = set(load(root / "data/checker.json"))
    result = dict(stub=manifest["stub"], reading=reading_quality(root, items, gold), arms={}, verdicts={})
    for arm in ARMS:
        cells = {name(w): one_cell(root / "out" / arm / name(w), items, gold, donors, name(w)) for w in data["withheld"]}
        result["arms"][arm], result["verdicts"][arm] = cells, verdict(cells)
    save(root / "scores.json", result)
    print("STUB READER. These numbers say nothing about ERGT." if manifest["stub"] else "Real readers.")
    print("\nreading:", *(f"\n  {k}: {v}" for k, v in result["reading"].items()))
    for arm in ARMS:                           # One table per arm. Arms are never added together.
        print("\n==", arm)
        for rule, c in result["arms"][arm].items():
            asked = [(q["pair"], q["status"], q["result"]) for q in c["lessons"]["graph"]["asked"]]
            print(f"\n {rule}: asked {asked}")
            print("  same budget:", {k: c["lessons"][k]["lesson"] for k in ("frequency_story", "frequency_journal")}, "random", c["lessons"]["random"])
            shown = {t: e["panels"] for t, e in c["episodes"].items()} or {"nothing learned": c["nothing_learned"]}
            for tag, rows in shown.items():
                for k, v in rows.items():
                    if k.count("/") == 1:
                        print(f"  {tag:9} {k:26} n {v['n']:3}  " + "  ".join(
                            f"{t} {v.get('before_' + t, 0)}>{v.get('after_' + t, 0)}" for t in ("correct", "wrong", "abstained")) + f"  gained {v['gained']} lost {v['lost']}")
        for k, v in result["verdicts"][arm].items():
            print(" ", k, v)


if __name__ == "__main__":
    main()
