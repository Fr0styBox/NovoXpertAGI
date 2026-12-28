# SPDX-License-Identifier: MIT
"""Admission of one narrow software reading, without a parser veto. Standard library only.

Routes: ``pure`` is a learned reader given no syntax facts, ``hybrid`` is one given declared
parser facts, ``parser`` is the ordinary parser reader. Every route freezes its reading before anything here runs. A
parser may confirm or contradict a single assertion that syntax establishes. Its silence,
or its refusal of a whole shape, never removes a well-formed inference: the reading stays
``unresolved`` and nothing may depend on it until independent evidence supports it.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import re

from .reader import ReadResult, Region
from .world import digest

PROFILE = "py.keyed_filter/2"
EVENT = "novoxpert.event/2"
SPAN_TYPES = frozenset({"position", "record", "key", "field", "condition", "insert_key",
                        "append_record"})
RELATIONS = frozenset({"provides", "component_0", "component_1", "component_2",
                       "component_3", "tested_by", "stored_by",
                       "emitted_by", "guards_unseen", "guards_seen"})
ROLES = {"record": (1, 1), "key": (1, 1), "condition": (1, 1), "insert_key": (1, 1),
         "append_record": (1, 1), "position": (0, 1), "field": (0, 4)}
ROUTES = {"pure": "ergt", "hybrid": "ergt", "parser": "ast-baseline", "fixture": "fixture"}
# Closed list. A reader, parser or teacher can never support its own claim under another name.
INDEPENDENT = frozenset({"reviewed-fixture-run", "owner-observation"})
FRAMES = {"state_scope": frozenset({"call", "process"}), "order": frozenset({"input", "other"})}
VERDICTS = frozenset({"confirmed", "contradicted", "silent"})


class Refused(ValueError):
    """A malformed reading. The message is the machine reason."""


@dataclass(frozen=True)
class Event:
    status: str  # admitted, unresolved, disputed, rejected, unavailable
    reason: str
    region: str
    route: str
    reader: str | None = None
    reading: str | None = None
    attrs: dict = field(default_factory=dict)
    roles: dict = field(default_factory=dict)
    assertions: tuple = ()   # (assertion, verdict) in canonical order
    supplied: dict = field(default_factory=dict)
    support: tuple = ()      # digests of independent evidence
    open_fields: tuple = ()  # quoted text inside the key that no component claims: a hint only

    @property
    def usable(self):
        """Only these two states may be consumed by a rule, a lesson or a plan."""
        return self.status == "admitted" or (self.status == "unresolved" and bool(self.support))

    def as_dict(self):
        return {"schema": EVENT, "profile": PROFILE, "status": self.status,
                "reason": self.reason, "region": self.region, "route": self.route,
                "reader": self.reader, "reading": self.reading, "attrs": self.attrs,
                "roles": self.roles, "assertions": [list(a) for a in self.assertions],
                "supplied": self.supplied, "support": list(self.support),
                "open_fields": list(self.open_fields)}

    @property
    def digest(self):
        return digest(self.as_dict())


def _structure(bindings, text):
    types, relations = {}, []
    for b in bindings:
        piece = text[b.span[0]:b.span[1]]
        if not piece or piece != piece.strip():
            raise Refused("span")
        if b.relation == "type":
            if b.tail not in SPAN_TYPES:
                raise Refused("vocabulary")
            if b.head in types:
                raise Refused("mention")
            types[b.head] = (b.tail, b.span)
        elif b.relation in RELATIONS:
            relations.append(b)
        else:
            raise Refused("vocabulary")
    for b in relations:
        if b.head not in types or b.tail not in types:
            raise Refused("mention")
        if b.span not in (types[b.head][1], types[b.tail][1]):
            raise Refused("span")
    # One statement may both store the key and emit the record. No other two roles coincide.
    taken = [s for kind, s in types.values() if kind != "append_record"]
    emits = {s for kind, s in types.values() if kind == "append_record"}
    if len(set(taken)) != len(taken) or emits & {
            s for kind, s in types.values() if kind not in ("append_record", "insert_key")}:
        raise Refused("span")
    for kind, (low, high) in ROLES.items():
        if not low <= sum(t[0] == kind for t in types.values()) <= high:
            raise Refused("cardinality:" + kind)
    one = {t[0]: m for m, t in types.items() if t[0] != "field"}
    fields = [m for m, t in types.items() if t[0] == "field"]
    edges = [(b.head, b.relation, b.tail) for b in relations]
    if len(set(edges)) != len(edges):
        raise Refused("pattern")
    parts = sorted((r, h) for h, r, t in edges if r.startswith("component_"))
    if ([r for r, _ in parts] != ["component_%d" % i for i in range(len(parts))] or not parts
            or any(r.startswith("component_") and t != one["key"] for _, r, t in edges)):
        raise Refused("pattern")
    sources = [h for _, h in parts]
    if sorted(h for h in sources if h in fields) != sorted(fields) or any(
            h not in fields and h != one.get("position") for h in sources):
        raise Refused("pattern")
    guards = {r for _, r, _ in edges if r.startswith("guards_")}
    if len(guards) != 1:
        raise Refused("control_effect")
    side = guards.pop()
    need = {(one["record"], "provides", f) for f in fields}
    need |= {(h, r, one["key"]) for r, h in parts}
    need |= {(one["key"], "tested_by", one["condition"]), (one["key"], "stored_by", one["insert_key"]),
             (one["record"], "emitted_by", one["append_record"]),
             (one["condition"], side, one["insert_key"]),
             (one["condition"], side, one["append_record"])}
    if set(edges) != need:
        raise Refused("pattern")
    key = types[one["key"]][1]
    if any(not (key[0] <= types[f][1][0] and types[f][1][1] <= key[1]) for f in fields):
        raise Refused("span")
    names = []
    for mention in sources:
        if mention in fields:
            piece = text[slice(*types[mention][1])]
            if (len(piece) < 3 or piece[0] not in "\"'" or piece[-1] != piece[0]
                    or any(c in piece[1:-1] for c in "\\\"'")):
                raise Refused("lexical")
            names.append(piece[1:-1])
    if not text[slice(*types[one["record"]][1])].isidentifier():
        raise Refused("lexical")
    if len(set(names)) != len(names) or (names and one.get("position") in sources):
        raise Refused("pattern")
    spans = {m: list(s) for m, (_, s) in types.items()}
    roles = {k: spans[m] for k, m in one.items()}
    roles["field"] = [spans[m] for m in sources if m in fields]
    attrs = {"key_fields": names, "uses_position": one.get("position") in sources,
             "effect": "keep_unseen" if side == "guards_unseen" else "keep_seen",
             "state_scope": "unknown", "order": "unknown"}
    kind = {m: t[0] for m, t in types.items()}
    claims = [("type", kind[m], tuple(s)) for m, s in spans.items()]
    claims += [(r, tuple(spans[h]), tuple(spans[t])) for h, r, t in edges]
    # The parts must be the whole key. A reader that omits a part states a different rule.
    claims.append(("covers", tuple(tuple(spans[m]) for m in sources), tuple(key)))
    quoted = re.findall(r"""(['"])([^'"\\]*)\1""", text[key[0]:key[1]])
    extra = tuple(sorted({q for _, q in quoted} - set(names)))
    return attrs, roles, sorted(claims, key=repr), extra


def admit(region: Region, result: ReadResult, route, checker=None, supplied=None) -> Event:
    """Turn one frozen reading into an event. Pure: no journal write, no fallback.

    checker(text) returns None (nothing established) or an object with ``verdict(claim)``
    in VERDICTS and ``frame`` (None or a dict with state_scope and order).
    """
    if route not in ROUTES or region.task != PROFILE:
        raise ValueError("Unknown route or profile")
    if result.usable and ROUTES[route] != result.provider:
        raise ValueError("The route must name the provider that produced the reading")
    if result.usable and (route == "hybrid" and not (supplied or {}).get("parser")
                          or route == "pure" and "parser" in (supplied or {})):
        raise ValueError("Parser facts are declared on the hybrid route and absent on the pure one")
    base = dict(region=region.digest, route=route, reader=result.reader)
    if not result.usable:
        return Event("unavailable", f"reader_{result.status}:{result.reason}", **base)
    reading = result.reading
    if reading.source != region.source:
        return Event("rejected", "source", **base)
    if any(b.span[1] > len(region.text) for b in reading.bindings):
        return Event("rejected", "span", **base)
    value = digest(sorted([b.head, b.tail, b.relation, list(b.span)] for b in reading.bindings))
    try:
        attrs, roles, claims, extra = _structure(reading.bindings, region.text)
    except Refused as exc:
        return Event("rejected", str(exc), reading=value, **base)
    credit = {k: sorted(v) for k, v in (supplied or {}).items()}
    if route == "parser":                         # Said here, so that no caller can omit it.
        credit["parser"] = sorted({*credit.get("parser", ()), "bindings", "spans"})
    checks = checker(region.text) if checker else None
    verdicts = [checks.verdict(c) if checks else "silent" for c in claims]
    if not set(verdicts) <= VERDICTS:
        raise ValueError("Unknown verdict")
    common = dict(base, reading=value, roles=roles, open_fields=extra,
                  assertions=tuple((c, v) for c, v in zip(claims, verdicts)))
    if checks and checks.frame:
        attrs.update(checks.frame)
        credit.setdefault("parser", [])
        credit["parser"] = sorted(set(credit["parser"]) | {"frame"})
    if "contradicted" in verdicts:
        return Event("disputed", "syntax_conflict", attrs=attrs, supplied=credit, **common)
    if reading.ambiguous:
        return Event("unresolved", "alternatives", attrs=attrs, supplied=credit, **common)
    if "silent" in verdicts or "unknown" in (attrs["state_scope"], attrs["order"]):
        return Event("unresolved", "not_established", attrs=attrs, supplied=credit, **common)
    return Event("admitted", "syntax_established", attrs=attrs, supplied=credit, **common)


def dedup(attrs, rows, seen=None):
    """Indices kept by the rule an event states. None when a row lacks a key field.

    ``seen`` carries the state of an earlier call, for a state that outlives one call.
    """
    seen, kept = set() if seen is None else seen, []
    for i, row in enumerate(rows):
        if any(f not in row for f in attrs["key_fields"]):
            return None
        key = i if attrs["uses_position"] else tuple(row[f] for f in attrs["key_fields"])
        if (key not in seen) == (attrs["effect"] == "keep_unseen"):
            seen.add(key)
            kept.append(i)
    return kept


def discriminates(attrs, cases, others=()):
    """The cases must separate the event's rule from its nearest rivals."""
    rivals = [dict(attrs, effect="keep_seen" if attrs["effect"] == "keep_unseen" else "keep_unseen")]
    names = attrs["key_fields"]
    if not attrs["uses_position"]:
        rivals.append(dict(attrs, key_fields=[], uses_position=True))
        rivals += [dict(attrs, key_fields=[g for g in names if g != f]) for f in names]
        rivals += [dict(attrs, key_fields=[*names, f]) for f in others]
    for rival in rivals:
        answers = [(dedup(rival, c["rows"]), dedup(attrs, c["rows"])) for c in cases]
        if not any(a is not None and a != b for a, b in answers):
            return False
    return True


def _cases(cases, attrs):
    """Well-formed cases that show every key field, or None."""
    if type(cases) is not list or not cases:
        return None
    for case in cases:
        if type(case) is not dict or set(case) != {"rows", "kept"} or type(case["rows"]) is not list:
            return None
        if any(type(r) is not dict or not all(type(v) in (str, int) for v in r.values())
               or not set(attrs["key_fields"]) <= set(r) for r in case["rows"]):
            return None
        kept = case["kept"]
        if type(kept) is not list or any(type(i) is not int or not 0 <= i < len(case["rows"]) for i in kept):
            return None
    return cases


def _lifetime(attrs, repeat):
    """Which lifetimes two calls in a row on the same rows are compatible with, or None."""
    if type(repeat) is not dict or set(repeat) != {"rows", "kept"} or type(repeat["kept"]) is not list:
        return None
    pair = _cases([{"rows": repeat["rows"], "kept": k} for k in repeat["kept"]], attrs)
    if pair is None or len(pair) != 2 or not repeat["rows"]:
        return None
    state = set()
    carried = [dedup(attrs, repeat["rows"], state), dedup(attrs, repeat["rows"], state)]
    fresh = [dedup(attrs, repeat["rows"])] * 2
    return {name for name, kept in (("call", fresh), ("process", carried)) if kept == repeat["kept"]}


def support(event: Event, evidence) -> Event:
    """Attach independent behaviour evidence to an unresolved event, or dispute any event.

    evidence: {"origin", "region", "state_scope", "order", "cases": [{"rows", "kept"}]} and
      "repeat": {"rows", "kept": [first, second]}, two calls in a row on the same rows,
        needed when syntax does not establish how long the state lives;
      "row_fields": every column of a row, needed when syntax does not establish that the
        named fields are the whole key. The cases must then vary every other column.
    Malformed, foreign or weak evidence changes nothing. The origin must be on the closed
    list; whether that process really was independent is a matter for its own record.
    """
    needed = {"origin", "region", "state_scope", "order", "cases"}
    if (event.status not in ("admitted", "unresolved") or event.reason == "alternatives"
            or type(evidence) is not dict or not needed <= set(evidence)
            or not set(evidence) <= needed | {"repeat", "row_fields"}
            or not all(isinstance(evidence[k], str) for k in ("origin", *FRAMES))
            or evidence["origin"] not in INDEPENDENT or evidence["region"] != event.region
            or any(evidence[k] not in FRAMES[k] for k in FRAMES)):
        return event
    cases = _cases(evidence["cases"], event.attrs)
    if cases is None:
        return event
    columns = evidence.get("row_fields")
    if columns is not None and (type(columns) is not list or not all(isinstance(c, str) for c in columns)
                                or any(set(r) != set(columns) for c in cases for r in c["rows"])):
        return event
    lifetime = None
    if "repeat" in evidence:
        lifetime = _lifetime(event.attrs, evidence["repeat"])
        if lifetime is None:
            return event
    if any(event.attrs[k] not in ("unknown", evidence[k]) for k in FRAMES):
        return replace(event, status="disputed", reason="frame_conflict", support=())
    if lifetime is not None and evidence["state_scope"] not in lifetime:
        return replace(event, status="disputed", support=(),
                       reason="frame_conflict" if lifetime else "behaviour_conflict")
    if any(dedup(event.attrs, c["rows"]) != c["kept"] for c in cases):
        return replace(event, status="disputed", reason="behaviour_conflict", support=())
    if event.status == "admitted":
        return event                              # Nothing to add, but it could have been refuted.
    whole = any(c[0] == "covers" and v == "confirmed" for c, v in event.assertions)
    if not whole and columns is None and not event.attrs["uses_position"]:
        return event
    # A rule that keeps nothing looks the same under every lifetime. Otherwise show it.
    if event.attrs["state_scope"] == "unknown" and (lifetime is None or (
            len(lifetime) > 1 and event.attrs["effect"] == "keep_unseen")):
        return event
    value = digest(evidence)
    if value in event.support or not discriminates(
            event.attrs, cases, sorted(set(columns or ()) - set(event.attrs["key_fields"]))):
        return event
    return replace(event, attrs=dict(event.attrs, **{k: evidence[k] for k in FRAMES}),
                   support=event.support + (value,))
