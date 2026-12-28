"""Learn and decide on a plain list of relations, for every reader and every withheld rule. No torch, no journal.

  python -B learn.py [--root DIR] [--seconds 90]       restartable, repeat until "cells left 0"

One cell is one reader checkpoint (or the gold relations) and one withheld rule. All arms of a cell see the
same donors, the same checked answers and the same budget. journal.py repeats the primary arm on a journal.
"""
import argparse, random, sys, time
from collections import Counter
from common import *
from core.orchestration.composition import answer, question
from eliminate import BUDGET, hypotheses, seek

ORDERS, ORDER_SEED = 200, 72225006


class Checker:
    """What a person who knows the donor's family would say. It holds donors only, and no composition table."""
    def __init__(self, records):
        self.records = records

    def story(self, donor):
        """Who is c to a: the story's own question."""
        return self.records[donor]["answer"]

    def pair(self, donor, pair):
        """LEARN01's question: is there a, b, c with these two relations, and who is c to a?"""
        family = self.records[donor]["family"]
        found = {family[a][c] for a in family for b in family[a] if family[a][b] == pair[0]
                 for c in family[b] if c != a and family[b][c] == pair[1]}
        return found.pop() if len(found) == 1 and None not in found else None


def edges_of(rows):
    return [(h, w, t, str(n)) for n, (h, w, t) in enumerate(rows)]


def decide(edges, table, ask):
    a = answer(edges, table, *ask)
    return [a.status, a.relation]


def outcome(said, target):
    """correct, wrong or abstained. Without a right answer every answer is wrong. A conflict abstains."""
    if said[0] != "answered":
        return "abstained"
    return "correct" if target is not None and said[1] == target else "wrong"


def change(before, after, target):
    b, a = outcome(before, target), outcome(after, target)
    return "gained" if a == "correct" != b else "lost" if b == "correct" != a and a != "wrong" else \
        "lost and wrong" if b == "correct" != a else "new wrong" if a == "wrong" != b else ""


class Bank:
    """The generator's trees. Scores an admitted rule and is never part of a decision about admitting it."""
    def __init__(self, data):
        self.pairs, self.chains = data["pairs"], [(edges_of(e), t) for e, t in data["chains"]]
        self.before, self.known = {}, {}

    def score(self, table, without, lesson):
        key = (without, *lesson)
        if key not in self.known:
            solve = lambda t: [decide(e, t, ("0", str(len(e) // 2))) for e, _ in self.chains]
            if without not in self.before:
                self.before[without] = solve(table)
            tally = Counter(change(b, a, target) for b, a, (_, target) in
                            zip(self.before[without], solve({**table, tuple(lesson[:2]): {lesson[2]: "lesson"}}), self.chains))
            cases = self.pairs.get("+".join(lesson[:2]), {})
            self.known[key] = dict(chains=len(self.chains), changes=dict(tally), cases=sum(cases.values()),
                                   tree_agrees=round(cases.get(lesson[2], 0) / max(1, sum(cases.values())), 3))
        return self.known[key]


def cell(tag, pair, items, readings, data, checker, bank):
    table = {(a, b): {r: "rule"} for a, b, r in data["rules"] if [a, b] != list(pair)}
    truth = next([a, b, r] for a, b, r in data["rules"] if [a, b] == list(pair))
    words = sorted({w for rule in data["rules"] for w in rule})
    edges = {i["id"]: edges_of(readings[i["id"]]) for i in items}
    ask = {i["id"]: i["question"] for i in items}
    donors, scored = ([i["id"] for i in items if (i["group"] == "donor") == d] for d in (True, False))

    # Which donors the graph would ask about, and what each possible rule predicts, before any answer.
    state, predictions = Counter(), {}
    for d in donors:
        found = hypotheses(edges[d], table, words, ask[d])
        state["has an answer or a conflict" if found is None else "asks" if found else "no single rule can help"] += 1
        if found:
            predictions[d] = found
    right = {d: checker.story(d) for d in donors}
    line = lambda order, said: [(d, predictions[d], said[d]) for d in order if d in predictions]

    def permuted(rng):
        said = list(right.values())
        rng.shuffle(said)
        return dict(zip(donors, said))
    rng = random.Random(ORDER_SEED)
    shuffled = permuted(rng)
    arms = {"two": seek(line(donors, right), 2), "one": seek(line(donors, right), 1),
            "strict_two": seek(line(donors, right), 2, "strict"), "strict_one": seek(line(donors, right), 1, "strict"),
            "permuted_two": seek(line(donors, shuffled), 2), "permuted_one": seek(line(donors, shuffled), 1)}

    # LEARN01's questions about a pair, to the same donors, until the first answer.
    near = Counter()
    for d in donors:
        near.update((r, r2) for h, r, m, _ in edges[d] for m2, r2, t, _ in edges[d] if m2 == m and t != h and (r, r2) not in table)
    every = {(a, b): "any" for a in words for b in words}
    policy = {"question": lambda d: (lambda q: q and q["missing"])(question(edges[d], table, words, *ask[d], every)),
              "frequency": lambda d: min(answer(edges[d], table, *ask[d]).missing, key=lambda p: (-near[p], p))}
    for arm, choose in policy.items():
        arms[arm] = dict(lesson=None, answers=0)
        for d in list(predictions)[:BUDGET]:
            picked = choose(d)
            arms[arm]["answers"] += 1
            if picked and (said := checker.pair(d, picked)):
                arms[arm]["lesson"] = [*picked, said]
                break
    arms["told"] = dict(lesson=truth, answers=0)            # the harness names the rule: reading without learning
    arms["none"] = dict(lesson=None, answers=0)

    # The same donors in other orders, so that a comparison of readers does not rest on the luck of one order.
    orders = {a: Counter() for a in ("two", "one", "permuted_two")}
    spent = Counter()
    for _ in range(ORDERS):
        order = rng.sample(donors, len(donors))
        for arm, need, said in (("two", 2, right), ("one", 1, right), ("permuted_two", 2, permuted(rng))):
            got = seek(line(order, said), need)
            orders[arm][name(got["lesson"] or ["nothing"])] += 1
            spent[arm] += got["answers"]

    before, lessons = {s: decide(edges[s], table, ask[s]) for s in scored}, {}
    for lesson in {name(a["lesson"]) for a in arms.values() if a["lesson"]} | {l for c in orders.values() for l in c if l != "nothing"}:
        rule = lesson.split("+")
        after = {s: decide(edges[s], {**table, tuple(rule[:2]): {rule[2]: "lesson"}}, ask[s]) for s in scored}
        lessons[lesson] = dict(after={s: a for s, a in after.items() if a != before[s]}, right=rule == truth)
    for lesson in {name(arms[a]["lesson"]) for a in arms if arms[a]["lesson"]} | set(orders["two"]) - {"nothing"}:
        lessons[lesson]["bank"] = bank.score(table, tuple(pair), lesson.split("+"))
    return dict(truth=truth, donors=dict(state), arms=arms, before=before, lessons=lessons, orders={a: dict(c) for a, c in orders.items()},
                answers_per_order={a: n / ORDERS for a, n in spent.items()})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=str(HERE / "main"))
    p.add_argument("--seconds", type=float, default=90)
    a = p.parse_args()
    root, began = Path(a.root).resolve(), time.time()
    manifest, get = check_frozen(root), lambda f: load(root / "data" / f)
    items, gold, data = get("items.json"), get("gold.json"), get("rules.json")
    file = lambda tag, pair: root / "cells" / tag / (name(pair) + ".json")
    todo = [(t, tuple(w)) for t in (GOLD, *TAGS) for w in data["withheld"] if not file(t, w).exists()]
    if todo:
        with lock("learn02 learn", not manifest["stub"]):
            checker, bank, done = Checker(get("checker.json")), Bank(get("bank.json")), 0
            for tag, pair in todo:
                if time.time() - began > a.seconds:
                    break
                readings = {k: g["edges"] for k, g in gold.items()} if tag == GOLD else load(root / "readings" / (tag + ".json"))
                if len(readings) != len(items):
                    raise SystemExit(f"{tag} has not read every story yet")
                save(file(tag, pair), cell(tag, pair, items, readings, data, checker, bank))
                done += 1
            todo = todo[done:]
    print("cells left", len(todo), f"{time.time() - began:.0f} s")


if __name__ == "__main__":
    sys.exit(main())
