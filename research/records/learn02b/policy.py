"""LEARN02-B policy: which stored story is worth one question? A pure function of the current state.

It sees only: scope, a partial rule table, checked observations, a menu of donors with readable relations and
opaque IDs, the open task if there is one, and the budget. It never sees which rule is missing, the full table,
a checker, a target or how a case was built. Every candidate rule is one pair and one word that would complete
a failed derivation (part A's `hypotheses`), so choices are made inside the single-rule family.
"""
import itertools, sys
sys.path.insert(0, "<WORK>/opt06/learn02")
sys.dont_write_bytecode = True
from common import *
from core.orchestration.composition import answer
from eliminate import hypotheses, survivors

ALLOWED = {"scope", "table", "words", "observations", "menu", "task", "budget"}
SUPPORT = 2                                     # an admitted rule explains at least two checked stories


def edges_of(rows):
    return [(h, w, t, str(n)) for n, (h, w, t) in enumerate(rows)]


def predicted(story, table, words):
    """{rule: the answer it would give}. Empty when the graph already answers or no single rule helps."""
    found = hypotheses(edges_of(story["relations"]), table, words, story["question"]) or {}
    return {rule: said for said, rules in found.items() for rule in rules}


def believe(state):
    """(rules still alive, stories behind them). A rule that says something else on a checked story is out for good.
    A rule that says nothing about it is not refuted, but it earns no support."""
    asked = []
    for o in state["observations"]:
        if o["scope"] == state["scope"]:
            by = hypotheses(edges_of(o["relations"]), state["table"], state["words"], o["question"])
            if by:
                asked.append((by, o["answer"]))
    if asked:
        return survivors(asked, "agree")
    return set(predicted(state["task"], state["table"], state["words"])) if state.get("task") else set(), 0


def lesson(state):
    alive, support = believe(state)
    return list(next(iter(alive))) if len(alive) == 1 and support >= SUPPORT else None


def separation(says, alive):
    """Share of all pairs of living rules that give two known, different answers. Unknown counts as nothing."""
    counts, n = {}, len(alive)
    for rule in alive:
        if rule in says:
            counts[says[rule]] = counts.get(says[rule], 0) + 1
    known = sum(counts.values())
    apart = (known * known - sum(c * c for c in counts.values())) // 2
    return apart / (n * (n - 1) / 2) if n > 1 else 0.0


def narrowing(says, alive):
    """Expected share of the living rules that one answer would remove, if each of them is equally likely to be true.

    If rule h is true and predicts y, the answer y keeps only the rules that also predict y: the others are refuted or fall
    behind by one supporting story, which is exactly the rule of `believe`. If h is silent, nothing is gained. This is the
    score that fits the admission rule. `separation` ignores a donor that one rule explains and the others are silent on."""
    counts, n = {}, len(alive)
    for rule in alive & set(says):
        counts[says[rule]] = counts.get(says[rule], 0) + 1
    return sum(c * (n - c) for c in counts.values()) / (n * n) if n > 1 else 0.0


def choose(state, use_evidence=True, score=separation):
    """{"do": "ask" or "stop", "donor", "why", "scores", "alive", "support", "predicts"}. Nothing is asked here."""
    if set(state) - ALLOWED:
        raise ValueError("The policy may not see: " + ", ".join(sorted(set(state) - ALLOWED)))
    says = {d["id"]: predicted(d, state["table"], state["words"]) for d in state["menu"] if d["scope"] == state["scope"]}
    alive, support = believe(state) if use_evidence else (set().union(*says.values(), set()), 0)
    out = dict(do="stop", donor=None, alive=sorted(map(list, alive)), support=support, scores={},
               predicts={d: sorted({p[r] for r in alive if r in p}) for d, p in says.items()})
    if state["budget"] < 1:
        return dict(out, why="no budget")
    if not alive:
        return dict(out, why="nothing to explain or a conflict")
    if len(alive) == 1:
        if support >= SUPPORT:
            return dict(out, why="solved")
        rule, = alive                           # One explanation with one story behind it: look for a second story.
        able = sorted(d for d, p in says.items() if rule in p)
        return dict(out, do="ask", donor=able[0], why="confirm") if able else dict(out, why="cannot be confirmed")
    out["scores"] = {d: score(p, alive) for d, p in says.items()}
    best = max(out["scores"].values(), default=0)
    if best <= 0:
        return dict(out, why="no question can tell the explanations apart")
    donor = min((d for d in says if out["scores"][d] == best), key=lambda d: (-len(alive & set(says[d])), d))
    return dict(out, do="ask", donor=donor, why="separates")


def near(stories, table):
    """How often each unknown pair of relations occurs next to each other in the visible stories."""
    seen = {}
    for s in stories:
        for h, a, m in s["relations"]:
            for m2, b, t in s["relations"]:
                if m2 == m and t != h and (a, b) not in table:
                    seen[a, b] = seen.get((a, b), 0) + 1
    return seen


def frequent_pair(story, table, seen):
    gone = answer(edges_of(story["relations"]), table, *story["question"]).missing
    return min(gone, key=lambda p: (-seen.get(p, 0), p)) if gone else None


def choose_frequent(state):
    """LEARN01's frequency rule carried over to whole-story questions: the donor whose failed derivation holds the most
    frequent unknown pair. It ignores what was learned from the checked answers."""
    legal = [d for d in state["menu"] if d["scope"] == state["scope"]]
    seen = near([*legal, *state["observations"]], state["table"])
    ranked = [(-seen.get(p, 0), d["id"]) for d in legal if (p := frequent_pair(d, state["table"], seen))]
    return min(ranked)[1] if ranked else None
