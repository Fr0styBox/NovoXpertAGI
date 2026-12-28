"""Find one missing composition rule by elimination, from checked answers to stories' own questions.

Written for LEARN02, outside the application. It uses the application's `answer` unchanged and imports
nothing else from it, so the same procedure runs on a journal's records and on a plain list.

A donor is a story on which the graph has no answer. Its question is always "who is c to a", the question
of the story itself. The checked answer keeps every single rule (first, second, result) that would make
the failed derivation give exactly that answer.
"""
from collections import Counter
from core.orchestration.composition import answer

BUDGET = 12                                     # checked answers per withheld rule
SHARE = 1 / 3                                   # an admitted rule explains at least this share of them


def hypotheses(edges, table, words, ask):
    """{possible answer: rules that would give it}, or None when the graph has an answer or a conflict.

    Computed before anyone checks. An empty dict means that no single rule can complete the derivation.
    """
    now = answer(edges, table, *ask)
    if now.status != "missing":
        return None
    out = {}
    for pair in now.missing:
        for word in words:
            got = answer(edges, {**table, pair: {word: "hypothesis"}}, *ask)
            if got.status == "answered":
                out.setdefault(got.relation, set()).add((*pair, word))
    return out


def survivors(asked, mode):
    """(rules, donors that support them). asked: [(predictions, checked answer)] in order.

    "agree"   a rule is dropped when it gives a wrong answer on any checked donor. Of the rest, the rules
              that explain the largest number of donors survive. A donor that no rule explains, which is
              what a reading error usually causes, does not empty the set.
    "strict"  the plain intersection over all checked donors. One unexplained donor empties it for good.
    Without reading errors both give the same set.
    """
    explains = [set(p.get(y, ())) for p, y in asked]
    if mode == "strict":
        return set.intersection(*explains), len(asked)
    wrong = {h for p, y in asked for other, rules in p.items() if other != y for h in rules}
    support = Counter(h for e in explains for h in e if h not in wrong)
    most = max(support.values(), default=0)
    return {h for h, n in support.items() if n == most}, most


def seek(donors, donors_needed, mode="agree", budget=BUDGET):
    """Ask donors in order. Admit a rule as soon as exactly one survives with enough donors behind it:
    `donors_needed` of them, and at least a third of all donors checked so far.

    donors: [(name, predictions, checked answer)], only stories that at least one rule could complete.
    The checked answer is looked at only after the predictions were fixed. Nothing is ever admitted twice.
    """
    asked, trace = [], []
    for name, predictions, checked in donors[:budget]:
        asked.append((predictions, checked))
        alive, support = survivors(asked, mode)
        trace.append(dict(donor=name, answer=checked, explained=len(predictions.get(checked, ())), alive=len(alive), support=support))
        if len(alive) == 1 and support >= max(donors_needed, SHARE * len(asked)):
            rule, = alive
            behind = [n for (n, _, _), (p, y) in zip(donors, asked) if rule in p.get(y, ())]
            return dict(lesson=list(rule), donor=behind[-1], support=behind, answers=len(asked), end="admitted", trace=trace)
        if mode == "strict" and not alive:
            return dict(lesson=None, donor=None, support=[], answers=len(asked), end="emptied", trace=trace)
    return dict(lesson=None, donor=None, support=[], answers=len(asked), end="budget" if len(asked) == budget else "no more donors", trace=trace)
