# SPDX-License-Identifier: MIT
"""Bind stored relations, confirmations and taught rules to the text they came from.

The commands call a story by a name, and a name says nothing about independence. Here the
text is the origin. Two stories with the same text, apart from white space, have one origin
whatever they are called. Each confirmed relation, each confirmation, and each rule taught on
a story is bound to that origin in the world journal, so withdrawing the story stops all of
them, together with every renamed copy. A rule taught from a general reference is bound to
that reference in the same way.

``bind_origins`` looks at what is stored and binds whatever is still open. It can be repeated
and it also finishes an interrupted command and a journal from before this module.

It cannot recognize a reworded copy. A relation that was stored before text digests were kept
falls back to its region digest, which includes the story name.
"""
from __future__ import annotations

import json

from core.orchestration.world import Key, World, digest
from .world_bridge import graph

ORIGIN = "novoxpert.origin/1"
STORE = "origins"


def reference_root(text):
    return "reference:" + digest(" ".join(text.split()))


def root_of(world, record):
    """The origin of one relation record: its text, or its region when that is all we have."""
    known = world.provenance(record["key"]).get("text_digest")
    if known:
        return "text:" + known
    region = record["payload"].get("region_digest")
    return "region:" + region if region else None


def _origins(world, owner, scope):
    return [r for r in world.project(owner, scope)["records"]
            if r["origin"] == STORE and r["payload"].get("schema") == ORIGIN]


def _open_origin(world, owner, scope, root, name, kind):
    key = Key(owner, STORE, ORIGIN, digest([scope, root, name])[:32], 1)
    world.admit_evidence(key, "observation", scope, {"schema": ORIGIN, "kind": kind, "name": name, "root": root},
                         {"provider": "local-provenance"}, "supported", root=root, content=root)
    return key.text


def story_roots(world: World, owner, scope, story) -> set:
    """The origins stored under one story name."""
    return {root for r, _ in graph(world, owner, scope) if r["payload"].get("source") == story
            and (root := root_of(world, r))}


def origin_roots(world: World, owner, scope, kind, name) -> set:
    """The roots that were opened under one story or reference name."""
    return {o["payload"]["root"] for o in _origins(world, owner, scope)
            if (o["payload"]["kind"], o["payload"]["name"]) == (kind, name)}


def open_reference(world: World, owner, scope, text):
    _open_origin(world, owner, scope, reference_root(text), text, "reference")


def revoked(world: World, owner, scope) -> set:
    return set(world.evidence(owner, scope)["revoked"])


def bind_origins(world: World, owner, scope, taught_schema):
    """Bind every open relation, confirmation, teaching and taught rule of one scope."""
    opened = {}

    def origin(root, name, kind):
        if (root, name) not in opened:
            opened[root, name] = _open_origin(world, owner, scope, root, name, kind)
        return opened[root, name]

    state = world.evidence(owner, scope)
    unbound, dead = set(state["unbound"]), set(state["revoked"])
    records = world.project(owner, scope)["records"]

    def bind(record, upstream):
        if upstream:
            world.bind(Key(*json.loads(record["key"])), upstream=sorted(set(upstream)))
            unbound.discard(record["key"])

    for r, _ in graph(world, owner, scope):
        source, root = r["payload"].get("source"), root_of(world, r)
        # An unconfirmed copy of a withdrawn text stays visible as a proposal. ``confirm`` refuses it.
        if r["key"] in unbound and source and root and not (root in dead and r["state"] == "proposed"):
            bind(r, [origin(root, source, "story")])
    live = {r["key"] for r in records}
    for r in records:
        target = r["payload"].get("confirmed")
        if r["key"] in unbound and r["kind"] == "observation" and target in live and target not in unbound:
            bind(r, [target])
    for r in records:
        p = r["payload"]
        if r["key"] not in unbound or p.get("schema") != taught_schema:
            continue
        if p.get("story") is not None:
            bind(r, [o["key"] for o in _origins(world, owner, scope)
                     if (o["payload"]["kind"], o["payload"]["name"]) == ("story", p["story"])])
        elif p.get("reference"):
            bind(r, [origin(reference_root(p["reference"]), p["reference"], "reference")])
    taught = {r["key"] for r in records if r["payload"].get("schema") == taught_schema}
    for r in records:
        cited = r["payload"].get("depends_on") or []
        if (r["key"] in unbound and r["kind"] == "lesson" and cited and set(cited) <= taught
                and not set(cited) & unbound):
            bind(r, cited)


def withdraw_origin(world: World, owner, scope, kind, name, by, note, taught_schema):
    """Withdraw a story or a reference for good. Return what stopped with it, or None if unknown."""
    bind_origins(world, owner, scope, taught_schema)
    origins = [o for o in _origins(world, owner, scope) if o["payload"]["kind"] == kind]
    if kind == "story":
        roots = {o["payload"]["root"] for o in origins if o["payload"]["name"] == name}
    else:
        roots = {reference_root(name)} & {o["payload"]["root"] for o in origins}
    if not roots:
        return None
    names = {o["payload"]["name"] for o in origins if o["payload"]["root"] in roots}
    before = world.project(owner, scope)["records"]
    for root in sorted(roots):          # The note goes first, as for every other withdrawal.
        world.admit(Key(owner, "withdrawal:" + by, "novoxpert.withdrawal/1", digest([scope, root])[:32], 1),
                    "objection", scope, {"withdrawn_origin": root, "withdrawn_by": by, "note": note},
                    {"provider": "person", "verifier": by}, "supported")
        world.revoke_root(owner, scope, root, kind + " withdrawn")
    after = {r["key"] for r in world.project(owner, scope)["records"]}
    gone = [r for r in before if r["key"] not in after]
    return {kind: name, "same_origin": sorted(names - {name}),
            "relations_stopped": sum("head" in r["payload"] and r["state"] == "supported" for r in gone),
            "rules_stopped": sorted([*r["payload"]["compose"], r["payload"]["result"]]
                                    for r in gone if "compose" in r["payload"])}
