# SPDX-License-Identifier: MIT
"""Store what speaks against a rule, beside the rule and without touching it.

A challenge is an original observation with a root of its own, like a teaching. It names a
rule with its result and rests on the story or reference it came from. Two independent
challenges give a refutation, the mirror of a confirmation: one support set per pair, with
the same quorum. "Independent" means what it means for teachings.

Whether a rule is held follows from these records, see ``held_rules`` in composition.py. The
word is stored nowhere. A challenge belongs to the rule and its result and not to one
teaching, so it outlives the withdrawal of the rule and meets the same rule when it returns.
"""
from __future__ import annotations

import json

from core.orchestration.composition import CHALLENGE, REFUTATION, live_challenges
from core.orchestration.world import World
from .teachings import observe, settle_pairs


def challenges(world: World, owner, scope, rule=None) -> list[dict]:
    """The challenges that count, by name of the person."""
    found = []
    for r in live_challenges(world, owner, scope):
        p = r["payload"]
        if rule is None or p["refutes"] == list(rule):
            found.append({"key": r["key"], "rule": p["refutes"], "by": p["challenged_by"], "story": p["story"],
                          "reference": p["reference"], "note": p["note"], "roots": p["origin_roots"]})
    return sorted(found, key=lambda c: (c["by"], c["key"]))


def view(challenge) -> dict:
    return {k: challenge[k] for k in ("story", "reference", "by", "note")}


def record_view(challenge) -> dict:
    return dict(view(challenge), rule=challenge["rule"], record=json.loads(challenge["key"])[3])


def add(world: World, owner, scope, rule, roots, by, story, reference, note):
    observe(world, owner, scope, "challenge:" + by, CHALLENGE, [scope, *rule], {
        "schema": CHALLENGE, "refutes": list(rule), "challenged_by": by, "story": story,
        "reference": reference, "note": note}, roots, by)


def settle(world: World, owner, scope, rule):
    """Bring the refutation in line with the live challenges. Repeating it changes nothing."""
    settle_pairs(world, owner, scope, REFUTATION, "refutes", rule, challenges(world, owner, scope, rule))


def settle_all(world: World, owner, scope):
    for rule in sorted({tuple(c["rule"]) for c in challenges(world, owner, scope)}):
        settle(world, owner, scope, rule)
