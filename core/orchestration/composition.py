# SPDX-License-Identifier: MIT
"""Answer a relation question from supported records, or ask the one question that is missing.

Input is a list of directed relations and scoped composition rules, both read from the
world journal. ``answer`` uses supported records only and names every record it used.
When no answer follows, ``question`` derives the missing fact from the failed
derivation, lists rival rules and states what each predicts before anyone checks. It
never proposes a rule as true. A tie or two different answers gives ``conflict``.
"""
from __future__ import annotations

from dataclasses import dataclass

from .world import Key, World

RULE = "novoxpert.composition-rule/1"
CHALLENGE = "novoxpert.rule-challenge/1"
REFUTATION = "novoxpert.rule-refutation/1"
CONFIRMATION = "novoxpert.rule-confirmation/1"   # It has no field "compose", so it is never read as a rule.
MAX_HOPS = 4


@dataclass(frozen=True)
class Answer:
    status: str                      # answered, missing, conflict; ``decide`` also gives held
    relation: str | None = None
    used: tuple[str, ...] = ()       # record keys that the answer depends on
    missing: tuple[tuple[str, str], ...] = ()
    held: tuple[tuple[str, str, str], ...] = ()   # rules under doubt that stand in the way


def stored_rules(world: World, owner, scope) -> dict:
    """Every supported, live composition rule of one scope: {(first, second): {result: key}}.

    A rule stored before its teachings had roots of their own stays in the journal when the
    record it cites is withdrawn. It is left out here once none of the cited records is live.
    """
    table, records = {}, world.project(owner, scope)["records"]
    live = {r["key"].rpartition(",")[0] for r in records}          # any revision of the cited record
    for r in records:
        if r["kind"] == "lesson" and r["state"] == "supported" and "compose" in r["payload"]:
            cited = r["payload"].get("depends_on")
            if cited and not any(k.rpartition(",")[0] in live for k in cited):
                continue
            first, second = r["payload"]["compose"]
            table.setdefault((first, second), {})[r["payload"]["result"]] = r["key"]
    return table


def _paired(world, owner, scope, schema, field) -> set:
    """Rules named by a live lesson on independent pairs. The world journal checks its quorum."""
    return {tuple(r["payload"][field]) for r in world.project(owner, scope)["records"]
            if r["kind"] == "lesson" and r["state"] == "supported" and r["payload"].get("schema") == schema}


def confirmed_rules(world: World, owner, scope) -> set:
    """(first, second, result) of every live confirmation."""
    return _paired(world, owner, scope, CONFIRMATION, "confirms")


def live_challenges(world: World, owner, scope) -> list:
    """The records of challenges whose check and origin still stand."""
    revoked = set(world.evidence(owner, scope)["revoked"])
    return [r for r in world.project(owner, scope)["records"]
            if r["kind"] == "observation" and r["state"] == "supported"
            and r["payload"].get("schema") == CHALLENGE and not revoked & set(r["payload"]["origin_roots"])]


def held_rules(world: World, owner, scope) -> dict:
    """The stored rules under doubt, in the form of ``stored_rules``. Nothing may rest on them.

    One challenge holds a provisional rule. A confirmed one needs a refutation, which is two
    independent challenges.
    """
    sure, out = confirmed_rules(world, owner, scope), {}
    refuted = _paired(world, owner, scope, REFUTATION, "refutes")
    challenged = {tuple(r["payload"]["refutes"]) for r in live_challenges(world, owner, scope)}
    for pair, results in stored_rules(world, owner, scope).items():
        for result, key in results.items():
            if (*pair, result) in (refuted if (*pair, result) in sure else challenged):
                out.setdefault(pair, {})[result] = key
    return out


def rules(world: World, owner, scope) -> dict:
    """The rules to answer with. A held rule is left out, and ``held_rules`` gives it.

    One confirmed result that is not held outweighs the others for the same pair. Otherwise
    a pair keeps all its results, held ones too: doubt about one does not make its rival right.
    Use ``decide``, which takes no answer from a pair with several results.
    """
    table, sure, held = stored_rules(world, owner, scope), confirmed_rules(world, owner, scope), held_rules(
        world, owner, scope)
    for pair, results in list(table.items()):
        firm = {r: k for r, k in results.items() if (*pair, r) in sure and r not in held.get(pair, {})}
        if len(firm) == 1:
            table[pair] = firm
        elif len(results) == 1 and pair in held:
            del table[pair]
    return table


def answer(edges, table, start, goal) -> Answer:
    """edges: (head, relation, tail, key). Every simple path of at most MAX_HOPS is composed."""
    out = {}
    for h, r, t, k in edges:
        out.setdefault(h, []).append((r, t, k))
    found, missing = {}, set()

    def reduce(seq, keys):
        """All results of composing seq in any bracketing, with the records used."""
        if len(seq) == 1:
            return {seq[0]: keys}
        results = {}
        for cut in range(1, len(seq)):
            left, right = reduce(seq[:cut], keys[:cut]), reduce(seq[cut:], keys[cut:])
            for a, ka in left.items():
                for b, kb in right.items():
                    if (a, b) not in table:
                        missing.add((a, b))
                    for res, rule_key in table.get((a, b), {}).items():
                        results.setdefault(res, ka + kb + (rule_key,))
        return results

    def walk(node, seen, seq, keys):
        if node == goal and seq:
            for res, used in reduce(seq, keys).items():
                found.setdefault(res, tuple(sorted(set(used))))
            return
        if len(seq) == MAX_HOPS:
            return
        for r, t, k in sorted(out.get(node, ())):
            if t not in seen:
                walk(t, seen | {t}, seq + (r,), keys + (k,))
    walk(start, {start}, (), ())
    if len(found) == 1:
        (rel, used), = found.items()
        return Answer("answered", rel, used)
    if found:
        return Answer("conflict", None, tuple(sorted({k for v in found.values() for k in v})))
    return Answer("missing", None, (), tuple(sorted(missing)))


def _without_rivals(edges, table, start, goal) -> Answer:
    """``answer``, except that nothing may rest on a pair with several results."""
    a = answer(edges, table, start, goal)
    rivals = {k for results in table.values() if len(results) > 1 for k in results.values()}
    if a.status == "answered" and rivals & set(a.used):
        # Only one of the rival results led anywhere. That does not settle which one is right.
        b = answer(edges, {pair: r for pair, r in table.items() if len(r) == 1}, start, goal)
        return b if b.status == "answered" else Answer("conflict", None, a.used)
    return a


def decide(edges, table, held, start, goal) -> Answer:
    """Answer from ``rules`` and ``held_rules``, and say when only a held rule would answer.

    An answer that needs no held rule is given. Two results against each other are a
    ``conflict``. An answer that needs a held rule is ``held`` and names no relation.
    """
    a = _without_rivals(edges, table, start, goal)
    doubtful = {pair: results for pair, results in held.items() if pair not in table}
    if a.status != "missing" or not set(doubtful) & set(a.missing):
        return a
    b = _without_rivals(edges, {**table, **doubtful}, start, goal)
    names = {key: (*pair, result) for pair, results in doubtful.items() for result, key in results.items()}
    if b.status == "missing":
        return Answer("missing", None, (), b.missing, tuple(sorted(
            name for name in names.values() if name[:2] in a.missing)))
    return Answer("held" if b.status == "answered" else "conflict", None, tuple(k for k in b.used if k not in names),
                  (), tuple(sorted(names[k] for k in b.used if k in names)))


def question(edges, table, vocabulary, start, goal, checkable):
    """Choose one missing rule from the failed derivation and a case that can settle it.

    vocabulary: relation names already in the scope, the source of rival results.
    checkable: (first, second) -> a case name that a local verifier can inspect, other
    than the case under question. Returns None when nothing follows or can be checked.
    """
    now = answer(edges, table, start, goal)
    if now.status != "missing":
        return None
    options = []
    for pair in now.missing:
        if pair not in checkable:
            continue
        predicted = {}
        for rival in sorted(vocabulary):
            trial = {**table, pair: {rival: "hypothetical"}}
            predicted[rival] = answer(edges, trial, start, goal).relation
        if any(predicted.values()):
            options.append((-len({v for v in predicted.values() if v}), pair, predicted))
    if not options:
        return None
    _, pair, predicted = min(options, key=lambda o: (o[0], o[1]))
    return {"origin": "graph", "missing": pair, "check": checkable[pair],
            "rivals": sorted(predicted), "predicted_answer": predicted,
            "affects": [start, goal]}


def learn_rule(world: World, owner, scope, pair, result, evidence_payload, verifier, *, revision=1):
    """Store the verifier's observation, then a rule that cites it. Return the rule key."""
    seen = Key(owner, "verifier:" + verifier, "novoxpert.check/1", f"{scope}/{pair[0]}/{pair[1]}", revision)
    world.admit(seen, "observation", scope, evidence_payload,
                {"provider": "local-verifier", "verifier": verifier}, "supported")
    rule = Key(owner, "rules", RULE, f"{scope}/{pair[0]}/{pair[1]}", revision)
    world.admit(rule, "lesson", scope, {"compose": list(pair), "result": result, "depends_on": [seen.text]},
                {"provider": "local-rule", "verifier": verifier}, "proposed")
    world.promote(rule, seen)
    return rule
