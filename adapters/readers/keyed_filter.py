# SPDX-License-Identifier: MIT
"""Parser branch and per-assertion syntax checks for the profile py.keyed_filter/2.

``ParserReader`` is an ordinary, non-learned program, reported as such. ``syntax_checker``
answers one assertion at a time. ``contradicted`` is reserved for a short list of provable
conflicts; everything else it cannot establish is ``silent``. It never sees a whole reading
and never fills a missing one.
Nothing here executes the text.
"""
from __future__ import annotations

import ast
import io
import tokenize

from core.orchestration.profile import PROFILE
from core.orchestration.reader import Binding, Reading, ReadResult, _unavailable
from .ast_baseline import Unsupported, _Spans, extract

VERSION = "ast-baseline/2"


def truth(node, key, member):
    """Value of a membership test for a key that is, or is not, already in the state."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        inner = truth(node.operand, key, member)
        return None if inner is None else not inner
    if not isinstance(node, ast.Compare) or len(node.ops) != 1:
        return None
    op, right = node.ops[0], node.comparators[0]
    if isinstance(op, (ast.In, ast.NotIn)):
        if key(node.left) and isinstance(right, ast.Name):
            return member if isinstance(op, ast.In) else not member
        return None
    if (isinstance(op, (ast.Eq, ast.Is, ast.NotEq, ast.IsNot)) and isinstance(right, ast.Constant)
            and isinstance(right.value, bool)):
        inner = truth(node.left, key, member)
        if inner is None:
            return None
        return (inner == right.value) == isinstance(op, (ast.Eq, ast.Is))
    return None


def _tokens(text, at):
    """Character offsets where a token starts or ends, and the offset of every bracket."""
    out, brackets = set(), []
    try:
        for t in tokenize.generate_tokens(io.StringIO(text).readline):
            if t.type == tokenize.OP and t.string in "()[]{}" and t.start[0] <= len(at.starts):
                brackets.append((at.starts[t.start[0] - 1] + t.start[1], t.string))
            for line, column in (t.start, t.end):
                if line <= len(at.starts):
                    out.add(at.starts[line - 1] + column)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None, []
    return out, brackets


def _plain(part):
    """``name["literal"]``: the only key part whose meaning syntax alone fixes."""
    return (isinstance(part, ast.Subscript) and isinstance(part.value, ast.Name)
            and isinstance(part.slice, ast.Constant) and isinstance(part.slice.value, str))


class _Checks:
    """Facts of one parsed text, addressed by exact character span."""

    def __init__(self, text, tree):
        at = _Spans(text)
        self.text = text
        self.edges, self.brackets = _tokens(text, at)
        self.nodes = {}
        self.parent = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                self.parent[child] = node
            if hasattr(node, "lineno") and isinstance(node, (ast.expr, ast.stmt)):
                span = tuple(at(node))        # An expression wins over its bare statement.
                if span not in self.nodes or isinstance(self.nodes[span], ast.stmt):
                    self.nodes[span] = node
        self.loops = [n for n in ast.walk(tree) if isinstance(n, ast.For)]
        try:
            extract(text)
            self.frame = {"state_scope": "call", "order": "input"}
        except Unsupported:
            self.frame = None

    def _targets(self, loop):
        return loop.target.elts if isinstance(loop.target, ast.Tuple) else [loop.target]

    def _loop(self, node):
        while node in self.parent:
            node = self.parent[node]
            if isinstance(node, ast.For):
                return node
        return None

    def _function(self, node):
        while node in self.parent and not isinstance(node, ast.FunctionDef):
            node = self.parent[node]
        return node

    def _stores(self, inside, name):
        """Every place a name is bound in the enclosing function, by any syntax."""
        out = []
        for n in ast.walk(self._function(inside)):
            if isinstance(n, ast.Name):
                if n.id == name and not isinstance(n.ctx, ast.Load):
                    out.append(n)
            elif isinstance(n, ast.arg):
                if n.arg == name:
                    out.append(n)
            elif isinstance(n, (ast.Global, ast.Nonlocal)):
                if name in n.names:
                    out.append(n)
            else:                          # Imports, handlers, patterns, nested definitions.
                bound = [getattr(n, a, None) for a in ("asname", "rest", "name")]
                if name in [b.split(".")[0] for b in bound if isinstance(b, str)]:
                    out.append(n)
        return out

    def _same_value(self, used, declared):
        """Does a used expression carry the declared name? An alias is not a contradiction."""
        if not isinstance(used, ast.Name) or not isinstance(declared, ast.Name):
            return "silent"
        if used.id == declared.id:
            return "confirmed" if self._stores(used, used.id) == [declared] else "silent"
        # Provable only for the counter and the item of one enumerate().
        for loop in self.loops:
            targets = self._targets(loop)
            names = [t.id for t in targets if isinstance(t, ast.Name)]
            if (len(targets) == 2 and sorted(names) == sorted([used.id, declared.id])
                    and isinstance(loop.iter, ast.Call) and isinstance(loop.iter.func, ast.Name)
                    and loop.iter.func.id == "enumerate"
                    and all(len(self._stores(used, n)) == 1 for n in names)):
                return "contradicted"
        return "silent"

    def _key_name(self, key):
        """The name that holds the key expression inside the loop, if there is one."""
        up = self.parent.get(key)
        if isinstance(up, ast.Assign) and up.value is key and len(up.targets) == 1 and isinstance(
                up.targets[0], ast.Name):
            return up.targets[0].id
        return None

    def _holds_key(self, used, key):
        """Does a used expression carry the key? Reassignment and aliases stay open."""
        name = self._key_name(key)
        if name is None:
            return "confirmed" if ast.dump(used) == ast.dump(key) else "silent"
        return self._same_value(used, self.parent[key].targets[0])

    def _call(self, node, method):
        return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == method and len(node.args) == 1 and not node.keywords)

    def _type(self, kind, node):
        up = self.parent.get(node)
        if kind in ("record", "position"):
            if not isinstance(node, ast.Name):
                return "contradicted"
            if isinstance(node.ctx, ast.Load):    # A use, while a loop binds the same name.
                return "contradicted" if any(isinstance(t, ast.Name) and t.id == node.id
                                             for p in self.loops for t in self._targets(p)) else "silent"
            return "confirmed" if any(node in self._targets(p) for p in self.loops) else "silent"
        if kind == "condition":
            if isinstance(up, ast.If) and up.test is node:
                return "confirmed"
            return "contradicted" if (not isinstance(node, ast.expr) or isinstance(node, ast.Constant)
                                      or isinstance(getattr(node, "ctx", None), ast.Store)) else "silent"
        if kind in ("insert_key", "append_record"):
            if self._call(node, "add" if kind == "insert_key" else "append"):
                return "confirmed"
            # Provable only for plain names, constants and tests of them: these change nothing.
            inert = (ast.Name, ast.Constant, ast.Tuple, ast.Compare, ast.BoolOp, ast.UnaryOp,
                     ast.expr_context, ast.cmpop, ast.boolop, ast.unaryop)
            return "contradicted" if all(isinstance(n, inert) for n in ast.walk(node)) else "silent"
        if kind == "field":
            return "confirmed" if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                                   and isinstance(up, ast.Subscript) and up.slice is node) else "silent"
        if not isinstance(node, ast.expr) or isinstance(getattr(node, "ctx", None), ast.Store):
            return "contradicted"
        tested = isinstance(up, ast.Compare) and up.left is node
        return "confirmed" if self._loop(node) and (self._key_name(node) or tested) else "silent"

    def _state(self, name, inside):
        """True when a name is one fresh ``set()`` that is only tested and added to."""
        stores = self._stores(inside, name)
        if len(stores) != 1 or not isinstance(stores[0], ast.Name):
            return False
        target, up = stores[0], self.parent.get(stores[0])
        if isinstance(up, ast.Tuple) and isinstance(self.parent.get(up), ast.Assign):
            value = self.parent[up].value
            if not isinstance(value, ast.Tuple) or len(value.elts) != len(up.elts):
                return False
            value = value.elts[up.elts.index(target)]
        elif isinstance(up, ast.Assign) and len(up.targets) == 1:
            value = up.value
        else:
            return False
        if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
                and value.func.id == "set" and not value.args and not value.keywords):
            return False
        for n in ast.walk(self._function(inside)):
            if isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Load):
                user = self.parent.get(n)
                if not (isinstance(user, ast.Compare) and n in user.comparators
                        or isinstance(user, ast.Attribute) and user.attr == "add"):
                    return False
        return True

    def _effect(self, relation, test, effect):
        """Whether the effect runs for an unseen key, from the branch it is reached by."""
        branch = self.parent.get(test)
        if not isinstance(branch, ast.If):
            return None
        # The effect must be a direct statement of one block. Anything deeper stays open.
        statement = self.parent.get(effect)
        if not isinstance(statement, ast.Expr):
            return None
        if statement in branch.body or statement in branch.orelse:
            block = "then" if statement in branch.body else "else"
        else:
            body = getattr(self.parent.get(branch), "body", [])
            if (statement not in body or branch not in body
                    or body.index(statement) != body.index(branch) + 1 + sum(
                        isinstance(x, ast.Expr) for x in body[body.index(branch) + 1:body.index(statement)])
                    or body.index(statement) < body.index(branch) or branch.orelse
                    or len(branch.body) != 1 or not isinstance(branch.body[0], ast.Continue)):
                return None
            block = "else"
        arguments = effect.args if isinstance(effect, ast.Call) else []
        probe = [n for n in ast.walk(test) if isinstance(n, ast.Compare)
                 and isinstance(n.ops[0], (ast.In, ast.NotIn))]
        if (len(probe) != 1 or not arguments or not isinstance(probe[0].comparators[0], ast.Name)
                or not self._state(probe[0].comparators[0].id, test)
                or not (self._call(effect, "add") or self._call(effect, "append"))):
            return None
        left = ast.dump(probe[0].left)
        values = [truth(test, lambda n: ast.dump(n) == left, m) for m in (False, True)]
        if None in values or values[0] == values[1]:
            return None
        unseen = values[0] == (block == "then")
        return unseen == (relation == "guards_unseen")

    def _missing(self, span):
        """No node has this span. Provable only when it cuts a token or a bracket pair."""
        piece = self.text[span[0]:span[1]]
        if self.edges is None:
            return "silent"
        cuts = not {span[0], span[1]} <= self.edges
        inside = [b for at, b in self.brackets if span[0] <= at < span[1]]
        uneven = any(inside.count(a) != inside.count(b) for a, b in ("()", "[]", "{}"))
        return "contradicted" if cuts or uneven or piece[-1:] in ",:" else "silent"

    def verdict(self, claim):
        relation, head, tail = claim
        if relation == "covers":
            return self._covers(head, tail)
        if relation == "type":
            node = self.nodes.get(tail)
            return self._missing(tail) if node is None else self._type(head, node)
        a, b = self.nodes.get(head), self.nodes.get(tail)
        if a is None or b is None:
            return "silent"                       # The type assertion already says why.
        if relation == "provides":
            up = self.parent.get(b)
            return self._same_value(up.value, a) if isinstance(up, ast.Subscript) else "silent"
        if relation.startswith("component_"):
            place = int(relation[-1])
            parts = b.elts if isinstance(b, ast.Tuple) else [b]
            if all(_plain(p) for p in parts):
                if place < len(parts) and parts[place].slice is a:
                    return "confirmed"
                # A constant or repeated part shifts places without changing the rule.
                same = len({p.value.id for p in parts}) == 1
                distinct = len({p.slice.value for p in parts}) == len(parts)
                return "contradicted" if same and distinct else "silent"
            if place < len(parts) and not any(isinstance(p, ast.Starred) for p in parts):
                part = parts[place]
                return "confirmed" if _plain(part) and part.slice is a else self._same_value(part, a)
            return "silent"
        if relation == "tested_by":
            probes = [n for n in ast.walk(b) if isinstance(n, ast.Compare)
                      and isinstance(n.ops[0], (ast.In, ast.NotIn))]
            return self._holds_key(probes[0].left, a) if len(probes) == 1 else "silent"
        if relation in ("stored_by", "emitted_by"):
            if not (isinstance(b, ast.Call) and len(b.args) == 1):
                return "silent"
            return (self._holds_key if relation == "stored_by" else self._same_value)(b.args[0], a)
        answer = self._effect(relation, a, b)
        return "silent" if answer is None else "confirmed" if answer else "contradicted"

    def _covers(self, claimed, key):
        node = self.nodes.get(key)
        if node is None:
            return "silent"
        parts = node.elts if isinstance(node, ast.Tuple) else [node]
        if isinstance(node, ast.Name) and len(claimed) == 1:
            return "confirmed" if isinstance(self.nodes.get(claimed[0]), ast.Name) else "silent"
        if not all(_plain(p) for p in parts):
            return "silent"
        found = [self.nodes.get(c) for c in claimed]
        if found == [p.slice for p in parts]:
            return "confirmed"
        # Provable when another field of the same record takes part in the key.
        named = [p for p in parts if any(p.slice is f for f in found)]
        left = [p for p in parts if p.value.id in {n.value.id for n in named}
                and p.slice.value not in {n.slice.value for n in named}]
        return "contradicted" if left or not named else "silent"


def syntax_checker(text):
    try:
        return _Checks(text, ast.parse(text))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


class ParserReader:
    """The credited deterministic competitor. A refusal is its own outcome."""

    provider = "ast-baseline"

    def read(self, region, accept=None):
        if accept is not None and VERSION not in accept:
            return _unavailable("reader_version", "incompatible", VERSION)
        if region.task != PROFILE:
            return _unavailable("task_not_read", "unsupported_task", VERSION)
        try:
            raw = extract(region.text)
        except Unsupported as exc:
            return _unavailable(str(exc), reader=VERSION)
        text, spans, fields = region.text, {}, []
        for b in raw:
            if b["relation"] == "type":
                spans[b["head"]] = (b["tail"], tuple(b["span"]))
        checks = syntax_checker(text)
        for mention, (kind, span) in list(spans.items()):
            if kind == "field":
                node = checks.nodes[span]
                if not isinstance(node, ast.Subscript):
                    return _unavailable("unsupported_shape:key_field", reader=VERSION)
                place = next(s for s, n in checks.nodes.items() if n is node.slice)
                spans[mention] = (kind, place)
                fields.append(mention)
        if len(fields) > 4:
            return _unavailable("unsupported_shape:key_components", reader=VERSION)
        test, insert, append = (spans[k][1] for k in ("condition", "insert_key", "append_record"))
        try:
            side = next(r for r in ("guards_unseen", "guards_seen")
                        if checks.verdict((r, test, insert)) == "confirmed"
                        and checks.verdict((r, test, append)) == "confirmed")
        except (StopIteration, AttributeError):
            return _unavailable("unsupported_shape:effect", reader=VERSION)
        edges = [("record", "provides", f) for f in fields]
        edges += [(f, "component_%d" % i, "key") for i, f in enumerate(fields)]
        edges += [("key", "tested_by", "condition"), ("key", "stored_by", "insert_key"),
                  ("record", "emitted_by", "append_record"), ("condition", side, "insert_key"),
                  ("condition", side, "append_record")]
        bindings = [Binding(m, k, "type", s) for m, (k, s) in spans.items()]
        bindings += [Binding(h, t, r, spans[t][1]) for h, r, t in edges]
        return ReadResult("ast-baseline", "proposed", "ast_rule", VERSION, None,
                          Reading(region.source, tuple(bindings)))
