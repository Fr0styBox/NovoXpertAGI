# SPDX-License-Identifier: MIT
"""Value-flow relations for any Python function (profile py.flow/1). Standard library only.

The keyed-filter profile matches one whole function shape and so reads almost no ordinary
code. This one has no shape. It relates occurrences: which definitions can reach a use,
and what kind of step carries a value into the next definition. What syntax does not
settle is listed as unresolved and does not remove the rest of the reading.

It is an ordinary program over the syntax tree. It is not ERGT and learns nothing. Nothing
is executed, imported or evaluated. A definition is a binding of a name. Changing an object
is not one: a store into an attribute or item is listed as ``object_write``, and any call
may change its arguments.
"""
from __future__ import annotations

import ast
import warnings

from core.orchestration.reader import MAX_RESPONSE, Binding, Reading, ReadResult, _unavailable
from .ast_baseline import _Spans

PROFILE = "py.flow/1"
VERSION = "ast-flow/2"
UNBOUND = "unbound"
STEPS = ("alias", "project", "element", "collect", "operate", "call")
RELATIONS = frozenset({"reaches_must", "reaches_may", "returned", "tested"}
                      | {"step_" + s for s in STEPS})
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
_DYNAMIC = {"locals", "exec", "eval", "vars"}
WORK = 1_500_000    # Weighted steps before a function counts as too complex. A few seconds.
BINDING_BYTES = 90  # Smallest size of one relation in a reply.


def _annotations(a):
    return [x.annotation for x in a.posonlyargs + a.args + a.kwonlyargs + [a.vararg, a.kwarg]
            if x is not None and x.annotation is not None]


def _join(*states):
    live = [s for s in states if s is not None]
    if not live:
        return None
    out = {}
    for name in set().union(*live):
        out[name] = frozenset().union(*(s.get(name, frozenset({UNBOUND})) for s in live))
    return out


class TooComplex(ValueError):
    """The analysis or its reply would exceed a fixed limit."""


class _Frame:
    """Where control can leave a block: loop exits and exception edges."""

    def __init__(self):
        self.breaks, self.continues = [], []


class Flow:
    """Reaching definitions of one function, by structured abstract execution."""

    def __init__(self, function):
        self.function = function
        self.defs = {}         # id -> (node, name, kind)
        self.uses = {}         # Name node -> set of definition ids
        self.unresolved = {}   # node -> reason
        self.returns, self.tests = set(), set()
        self.sources = {}      # definition id -> [(Name node, step)]
        self.work = 0
        self.inner = set()     # Name nodes that belong to a nested or comprehension scope
        self.local, self.shared = self._scope()
        self._loops, self._raises, self._finals = [], [], []
        state = {}
        a = function.args
        for arg in a.posonlyargs + a.args + ([a.vararg] if a.vararg else []) + a.kwonlyargs + (
                [a.kwarg] if a.kwarg else []):
            state = self._define(arg, arg.arg, state, "parameter")
        self._block(function.body, state)
        # Nothing is dropped in silence: a name no rule has visited is reported as such.
        for statement in function.body:
            for n in ast.walk(statement):
                if (isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n not in self.uses
                        and n not in self.unresolved and n not in self.inner):
                    self.unresolved[n] = "not_analysed"

    # Scope ------------------------------------------------------------------
    def _scope(self):
        a = self.function.args
        names = {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs + [a.vararg, a.kwarg] if x}
        outer, late = set(), set()

        def visit(node, inside, lazy, target):
            """inside: a nested scope. lazy: code that runs at some later time, or never."""
            if isinstance(node, (ast.Global, ast.Nonlocal)):
                (late if inside else outer).update(node.names)
            elif isinstance(node, ast.Name) and not inside and not isinstance(node.ctx, ast.Load):
                if not target:
                    names.add(node.id)
                    if lazy:                   # A walrus in a generator binds this function's name.
                        late.add(node.id)
            elif not inside:
                if isinstance(node, (*_FUNCTIONS, ast.ClassDef)):
                    names.add(node.name)
                elif isinstance(node, ast.alias):
                    names.add((node.asname or node.name).split(".")[0])
                elif isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name:
                    names.add(node.name)
                elif isinstance(node, ast.MatchMapping) and node.rest:
                    names.add(node.rest)
            if isinstance(node, (*_FUNCTIONS, ast.Lambda, ast.ClassDef)):
                for child in ast.iter_child_nodes(node):
                    if child in getattr(node, "decorator_list", ()) or child in getattr(node, "bases", ()):
                        visit(child, inside, lazy, False)
                    elif isinstance(child, ast.keyword):
                        visit(child.value, inside, lazy, False)
                    elif isinstance(child, ast.arguments):
                        for d in child.defaults + [d for d in child.kw_defaults if d]:
                            visit(d, inside, lazy, False)
                        for note in _annotations(child):
                            visit(note, inside, True, False)
                    elif child is getattr(node, "returns", None):
                        visit(child, inside, True, False)
                    else:
                        visit(child, True, True, False)
                return
            lazy = lazy or isinstance(node, ast.GeneratorExp)
            for child in ast.iter_child_nodes(node):
                visit(child, inside, lazy, target or isinstance(node, ast.comprehension) and child is node.target)
        for statement in self.function.body:
            visit(statement, False, False, False)
        return names - outer, late & names

    def _define(self, node, name, state, kind, sources=()):
        if name not in self.local:
            self.unresolved[node] = "outer_scope"
            return state
        ident = (node.lineno, node.col_offset, node.end_lineno, node.end_col_offset, name)
        self.defs[ident] = (node, name, kind)
        known = self.sources.setdefault(ident, [])
        known += [s for s in sources if s not in known]
        return dict(state, **{name: frozenset({ident})})

    # Expressions ------------------------------------------------------------
    def _expr(self, node, state, shadow=frozenset()):
        """Record uses in evaluation order and return the state after the expression."""
        if node is None or state is None:
            return state
        if isinstance(node, ast.Name):
            if node.id in shadow:
                self.inner.add(node)
            elif isinstance(node.ctx, ast.Load):
                self._note(state)
                self._use(node, state)
            return state
        if isinstance(node, ast.Constant):
            return state
        if isinstance(node, ast.NamedExpr):
            state = self._expr(node.value, state, shadow)
            return self._define(node.target, node.target.id, state, "assign", self._inputs(node.value, shadow))
        if isinstance(node, ast.BoolOp):
            state = self._expr(node.values[0], state, shadow)
            for value in node.values[1:]:
                self._note(state)
                state = _join(state, self._expr(value, state, shadow))
            return state
        if isinstance(node, ast.Compare) and len(node.ops) > 1:      # a < b < c may stop early.
            state = self._expr(node.comparators[0], self._expr(node.left, state, shadow), shadow)
            for value in node.comparators[1:]:
                self._note(state)
                state = _join(state, self._expr(value, state, shadow))
            self._note(state)
            return state
        if isinstance(node, ast.IfExp):
            state = self._expr(node.test, state, shadow)
            self._note(state)
            return _join(self._expr(node.body, state, shadow), self._expr(node.orelse, state, shadow))
        if isinstance(node, ast.Lambda):
            for x in node.args.defaults + [d for d in node.args.kw_defaults if d]:
                state = self._expr(x, state, shadow)
            self._closure(node.body, self._params(node.args), shadow)
            return state
        if isinstance(node, _COMPREHENSIONS):
            return self._comprehension(node, state, shadow)
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                state = self._expr(v, self._expr(k, state, shadow), shadow)
            self._note(state)
            return state
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _DYNAMIC:
            self.unresolved[node] = "dynamic_names"
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "super"
                and not node.args):
            self.unresolved[node] = "implicit_receiver"      # super() reads the first parameter.
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.keyword):
                child = child.value
            if isinstance(child, ast.expr):
                state = self._expr(child, state, shadow)
        self._note(state)
        return state

    def _comprehension(self, node, state, shadow):
        lazy = isinstance(node, ast.GeneratorExp)
        parts = [node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]
        state = self._expr(node.generators[0].iter, state, shadow)     # Always evaluated at once.

        def run(i, st, hidden):
            """All passes of generator i and everything inside it."""
            if i == len(node.generators):
                for part in parts:
                    st = self._expr(part, st, hidden)
                return st
            g = node.generators[i]
            if i:
                st = self._expr(g.iter, st, hidden)
            hidden = hidden | {n.id for n in ast.walk(g.target) if isinstance(n, ast.Name)
                               and isinstance(n.ctx, ast.Store)}
            while True:
                now, stops = st, []
                self._note(now)
                for n in ast.walk(g.target):
                    now = self._expr(n, now, hidden) if isinstance(n, ast.Name) else now
                for test in g.ifs:
                    now = self._expr(test, now, hidden)
                    self._note(now)
                    stops.append(now)
                again = _join(st, *stops, run(i + 1, now, hidden))
                if again == st:
                    return st
                st = again
        if not lazy:
            state = run(0, state, shadow)
            self._note(state)
            return state
        hidden = frozenset()
        for i, g in enumerate(node.generators):
            if i:
                self._closure(g.iter, hidden, shadow)
            hidden = hidden | {n.id for n in ast.walk(g.target) if isinstance(n, ast.Name)
                               and isinstance(n.ctx, ast.Store)}
            for x in [g.target, *g.ifs]:
                self._closure(x, hidden, shadow)
        for part in parts:
            self._closure(part, hidden, shadow)
        return state

    def _params(self, a):
        return {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs + [a.vararg, a.kwarg] if x}

    def _closure(self, node, own=frozenset(), shadow=frozenset(), reason="captured"):
        """Uses inside a nested scope run later, so no definition is claimed for them."""
        for n in ast.walk(node):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                self.inner.add(n)
                if n.id in self.local - own - shadow:
                    self.unresolved.setdefault(n, reason)
                elif n.id in _DYNAMIC and n.id not in own:
                    self.unresolved.setdefault(n, "dynamic_names")

    def _use(self, node, state):
        if node.id not in self.local:
            self.unresolved[node] = "outer_name"
        elif node.id in self.shared:
            self.unresolved[node] = "rebound_in_closure"
        else:
            self.uses.setdefault(node, set()).update(state.get(node.id, {UNBOUND}))

    def _inputs(self, value, shadow=frozenset(), step=None):
        """Names that feed a value, each with the least transparent step on its way."""
        out = []

        def visit(node, kind, hidden):
            if isinstance(node, ast.Name):
                if isinstance(node.ctx, ast.Load) and node.id not in hidden:
                    out.append((node, kind))
                return
            if isinstance(node, ast.Lambda) or node is None:
                return
            if isinstance(node, ast.NamedExpr):
                return visit(node.value, kind, hidden)
            rank = {"alias": 0, "project": 1, "element": 2, "collect": 3, "operate": 4, "call": 5}
            up = lambda k: k if rank[k] > rank[kind] else kind
            if isinstance(node, ast.IfExp):
                for part in (node.body, node.orelse):
                    visit(part, kind, hidden)
                return visit(node.test, up("operate"), hidden)
            if isinstance(node, ast.Attribute):
                return visit(node.value, up("project"), hidden)
            if isinstance(node, ast.Subscript):
                visit(node.value, up("project"), hidden)
                return visit(node.slice, up("operate"), hidden)
            if isinstance(node, _COMPREHENSIONS):
                for g in node.generators:
                    visit(g.iter, up("collect"), hidden)
                    hidden = hidden | {n.id for n in ast.walk(g.target) if isinstance(n, ast.Name)}
                    for test in g.ifs:
                        visit(test, up("operate"), hidden)
                for part in ([node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]):
                    visit(part, up("collect"), hidden)
                return
            kind = up("collect" if isinstance(node, (ast.Tuple, ast.List, ast.Set, ast.Dict, ast.Starred,
                                                    ast.JoinedStr, ast.FormattedValue))
                      else "call" if isinstance(node, (ast.Call, ast.Await, ast.Yield, ast.YieldFrom))
                      else "operate")
            for child in ast.iter_child_nodes(node):
                child = child.value if isinstance(child, ast.keyword) else child
                if isinstance(child, ast.expr):
                    visit(child, kind, hidden)
        visit(value, step or "alias", shadow)
        return out

    def _assign(self, target, state, sources, kind="assign"):
        if state is None:
            return None
        if isinstance(target, ast.Name):
            return self._define(target, target.id, state, kind, sources)
        if isinstance(target, ast.Starred):
            return self._assign(target.value, state, sources, kind)
        if isinstance(target, (ast.Tuple, ast.List)):
            self._note(state)                               # Unpacking may fail half way.
            wider = [(n, "element" if s in ("alias", "project") else s) for n, s in sources]
            for part in target.elts:
                state = self._assign(part, state, wider, kind)
            return state
        for part in ([target.value] if isinstance(target, ast.Attribute) else [target.value, target.slice]):
            state = self._expr(part, state)
        self.unresolved[target] = "object_write"
        self._note(state)
        return state

    def _delete(self, target, state):
        if isinstance(target, (ast.Tuple, ast.List)):
            for part in target.elts:
                state = self._delete(part, state)
            return state
        self._note(state)
        if not isinstance(target, ast.Name):
            return self._assign(target, state, [])
        if target.id not in self.local:
            self.unresolved[target] = "outer_scope"
            return state
        return {**state, target.id: frozenset({UNBOUND})}

    # Statements -------------------------------------------------------------
    def _note(self, state):
        if self._raises and state is not None:
            cell = self._raises[-1]            # Shared by every view of the stack, see _leave.
            if cell[1] is not state:
                self.work += len(state)
                cell[:] = _join(cell[0], state), state

    def _block(self, statements, state):
        for s in statements:
            if state is None:
                return None
            state = self._statement(s, state)
        return state

    def _leave(self, state, kind):
        """Run enclosing finally blocks for a return, break or continue."""
        stop = self._loops[-1].depth if kind != "return" and self._loops else 0
        saved, raises, loops = self._finals, self._raises, self._loops
        for i in range(len(saved) - 1, stop - 1, -1):
            body, level, inside = saved[i]
            self._finals, self._raises, self._loops = saved[:i], raises[:level], loops[:inside]
            state = body(state)
            if state is None:
                break
        self._finals, self._raises, self._loops = saved, raises, loops
        return state

    def _finally(self, body):
        """Register what runs when control leaves the current block."""
        self._finals.append((body, len(self._raises), len(self._loops)))

    def _truth(self, node):
        return bool(node.value) if isinstance(node, ast.Constant) else None

    def _test(self, node, state):
        self.tests.update(n for n, _ in self._inputs(node))
        state = self._expr(node, state)
        if self._truth(node) is None:
            self._note(state)
        return state

    def _loop(self, node, state, head, constant=None):
        frame = _Frame()
        frame.depth = len(self._finals)
        entry, end = state, None
        while True:
            frame.breaks, frame.continues = [], []
            tested, body_in = head(entry)
            self._loops.append(frame)
            out = self._block(node.body, body_in if constant is not False else None)
            self._loops.pop()
            again = _join(state, out, *frame.continues)
            end = tested if constant is not True else None
            if again == entry:
                break
            entry = again
        if node.orelse:
            end = self._block(node.orelse, end) if end is not None else None
        return _join(end, *frame.breaks)

    def _statement(self, s, state):
        self._note(state)
        self.work += 20 + len(state)
        if self.work > WORK:
            raise TooComplex
        if isinstance(s, (ast.Assign, ast.AnnAssign)):
            if s.value is None:
                return state if isinstance(s.target, ast.Name) else self._assign(s.target, state, [])
            state = self._expr(s.value, state)
            for target in (s.targets if isinstance(s, ast.Assign) else [s.target]):
                state = self._assign(target, state, self._inputs(s.value))
            return state
        if isinstance(s, ast.AugAssign):
            sources = [(n, "operate" if k != "call" else k) for n, k in self._inputs(s.value)]
            if isinstance(s.target, ast.Name):
                self._use(s.target, state)
                state = self._expr(s.value, state)
                self._note(state)
                return self._define(s.target, s.target.id, state, "assign", [(s.target, "operate"), *sources])
            return self._expr(s.value, self._assign(s.target, state, []))
        if isinstance(s, ast.Return):
            state = self._expr(s.value, state)
            if s.value is not None:
                self.returns.update(n for n, _ in self._inputs(s.value))
            self._leave(state, "return")
            return None
        if isinstance(s, ast.Raise):
            state = self._expr(s.cause, self._expr(s.exc, state))
            self._note(state)
            return None
        if isinstance(s, (ast.Break, ast.Continue)):
            out = self._leave(state, "loop")
            if out is not None:
                (self._loops[-1].breaks if isinstance(s, ast.Break) else self._loops[-1].continues).append(out)
            return None
        if isinstance(s, ast.If):
            state, constant = self._test(s.test, state), self._truth(s.test)
            return _join(self._block(s.body, state if constant is not False else None),
                         self._block(s.orelse, state if constant is not True else None))
        if isinstance(s, ast.While):
            def head(entry):
                state = self._test(s.test, entry)
                return state, state
            return self._loop(s, state, head, self._truth(s.test))
        if isinstance(s, (ast.For, ast.AsyncFor)):
            state = self._expr(s.iter, state)
            sources = self._inputs(s.iter, step="element")

            def head(entry):
                self._note(entry)
                return entry, self._assign(s.target, entry, sources, "loop")
            return self._loop(s, state, head)
        if isinstance(s, (ast.With, ast.AsyncWith)):
            return self._with(s.items, s.body, state)
        if isinstance(s, (ast.Try, getattr(ast, "TryStar", ast.Try))):
            return self._try(s, state)
        if isinstance(s, ast.Match):
            return self._match(s, state)
        if isinstance(s, (*_FUNCTIONS, ast.ClassDef)):
            generic = {p.name for p in getattr(s, "type_params", ())}
            for x in s.decorator_list:
                state = self._expr(x, state)
            if isinstance(s, ast.ClassDef):
                for x in s.bases + [k.value for k in s.keywords]:
                    state = self._expr(x, state, frozenset(generic))
                self._closure(ast.Module(s.body, []), generic)
            else:
                for x in s.args.defaults + [d for d in s.args.kw_defaults if d]:
                    state = self._expr(x, state)
                # Run now, later or never, depending on the Python version and the module.
                for x in _annotations(s.args) + ([s.returns] if s.returns else []):
                    self._closure(x, generic, reason="annotation")
                self._closure(ast.Module(s.body, []), generic | self._params(s.args))
            for p in getattr(s, "type_params", ()):
                self._closure(p, generic)
            return self._define(s, s.name, state, "definition")
        if hasattr(ast, "TypeAlias") and isinstance(s, ast.TypeAlias):
            generic = {p.name for p in s.type_params}
            for x in [s.value, *s.type_params]:
                self._closure(x, generic)
            return self._define(s.name, s.name.id, state, "definition")
        if isinstance(s, (ast.Import, ast.ImportFrom)):
            for alias in s.names:
                self._note(state)
                state = self._define(alias, (alias.asname or alias.name).split(".")[0], state, "import")
            return state
        if isinstance(s, ast.Delete):
            for target in s.targets:
                state = self._delete(target, state)
            return state
        if isinstance(s, ast.Assert):
            state = self._test(s.test, state)
            self._note(state)
            self._note(self._expr(s.msg, state))
            return state
        if isinstance(s, ast.Expr):
            return self._expr(s.value, state)
        return state                                        # pass, global, nonlocal

    def _protected(self, run):
        """Run a block and collect the states from which it can raise."""
        self._raises.append([None, None])
        out = run()
        return out, self._raises.pop()[0]

    def _with(self, items, body, state):
        if not items:
            return self._block(body, state)
        item = items[0]
        state = self._expr(item.context_expr, state)
        self._note(state)

        def run():
            inner = state
            if item.optional_vars is not None:
                inner = self._assign(item.optional_vars, inner, self._inputs(item.context_expr, step="call"))
            return self._with(items[1:], body, inner)
        def leave(st):
            self._note(st)                                  # __exit__ itself may raise.
            return st
        self._finally(leave)
        out, raised = self._protected(run)
        self._finals.pop()
        self._note(out)
        self._note(raised)
        return _join(out, raised)                           # __exit__ may suppress the exception.

    def _try(self, s, state):
        def final(st):
            return self._block(s.finalbody, st)

        def guarded():
            out, raised = self._protected(lambda: self._block(s.body, state))
            ends = [self._block(s.orelse, out) if s.orelse else out]
            if hasattr(ast, "TryStar") and isinstance(s, ast.TryStar):
                for h in s.handlers if raised is not None else ():      # Several clauses may run.
                    raised = self._expr(h.type, raised)
                    after, failed = self._protected(lambda: self._handler(h, raised))
                    raised = _join(raised, after, failed)
                self._note(raised)
                return _join(*ends, raised)
            for h in s.handlers:
                if raised is None:
                    break
                self._note(raised)
                raised = self._expr(h.type, raised)
                ends.append(self._handler(h, raised))
            else:
                self._note(raised)
            return _join(*ends)
        if not s.finalbody:
            return guarded()
        self._finally(final)
        out, raised = self._protected(guarded)
        self._finals.pop()
        if raised is not None:
            self._note(final(raised))
        return final(out) if out is not None else None

    def _handler(self, h, state):
        if h.name is None:
            return self._block(h.body, state)
        state = self._define(h, h.name, state, "exception")

        def clear(st):
            return None if st is None else {**st, h.name: frozenset({UNBOUND})}
        self._finally(clear)
        out, raised = self._protected(lambda: self._block(h.body, state))
        self._finals.pop()
        self._note(clear(raised))
        return clear(out)

    def _match(self, s, state):
        state = self._expr(s.subject, state)
        sources = [(n, "element" if k in ("alias", "project") else k) for n, k in self._inputs(s.subject)]
        ends = []
        for case in s.cases:
            if state is None:
                break
            bound = self._pattern(case.pattern, state, state, sources)
            self._note(state)
            total = isinstance(case.pattern, ast.MatchAs) and case.pattern.pattern is None
            if case.guard is not None:
                bound = self._test(case.guard, bound)
            ends.append(self._block(case.body, bound))
            state = (_join(state, bound) if case.guard is not None and not total else
                     bound if case.guard is not None else None if total else state)
        return _join(state, *ends)

    def _pattern(self, p, state, before, sources):
        """Names a pattern binds. Its values are read before any of them is bound."""
        if isinstance(p, ast.MatchOr):
            return _join(*(self._pattern(q, state, before, sources) for q in p.patterns))
        for x in [getattr(p, "value", None), getattr(p, "cls", None), *getattr(p, "keys", ())]:
            if isinstance(x, ast.expr):
                self._expr(x, before)
        for q in [getattr(p, "pattern", None), *getattr(p, "patterns", ()), *getattr(p, "kwd_patterns", ())]:
            if q is not None:
                state = self._pattern(q, state, before, sources)
        name = getattr(p, "name", None) or getattr(p, "rest", None)
        return self._define(p, name, state, "pattern", sources) if name else state

    # Queries ----------------------------------------------------------------
    def edges(self):
        """Definition-to-definition steps through resolved uses."""
        out = set()
        for target, inputs in self.sources.items():
            for use, step in inputs:
                for source in self.uses.get(use, ()):
                    if source != UNBOUND:
                        out.add((source, step, target))
        return out

    def depth(self):
        """Longest chain of value steps. Definitions in one loop cycle count once."""
        graph = {d: set() for d in self.defs}
        for a, _, b in self.edges():
            graph[a].add(b)
        order, seen = [], set()
        for root in graph:
            stack = [(root, iter(graph[root]))] if root not in seen else []
            seen.add(root)
            while stack:
                node, it = stack[-1]
                nxt = next((n for n in it if n not in seen), None)
                if nxt is None:
                    order.append(node)
                    stack.pop()
                else:
                    seen.add(nxt)
                    stack.append((nxt, iter(graph[nxt])))
        back = {d: set() for d in graph}
        for a in graph:
            for b in graph[a]:
                back[b].add(a)
        group, best = {}, {}
        for root in reversed(order):
            if root in group:
                continue
            todo, members = [root], set()
            group[root] = root
            while todo:
                n = todo.pop()
                members.add(n)
                for m in back[n]:
                    if m not in group:
                        group[m] = root
                        todo.append(m)
            best[root] = max((best[group[p]] + 1 for n in members for p in back[n] if group[p] != root), default=0)
        return max(best.values(), default=0)


def _value(node, test, member):
    """Three-valued truth of a condition when one membership test is fixed."""
    if node is test:
        return member == isinstance(test.ops[0], ast.In)
    if isinstance(node, ast.Constant):
        return bool(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        inner = _value(node.operand, test, member)
        return None if inner is None else not inner
    if isinstance(node, ast.BoolOp):
        parts, stop = [_value(v, test, member) for v in node.values], isinstance(node.op, ast.Or)
        return stop if stop in parts else None if None in parts else not stop
    if (isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], (ast.Eq, ast.Is))
            and isinstance(node.comparators[0], ast.Constant) and isinstance(node.comparators[0].value, bool)):
        inner = _value(node.left, test, member)
        return None if inner is None else inner == node.comparators[0].value
    return None


_FRESH = {"set", "dict", "list", "defaultdict", "OrderedDict", "Counter", "deque"}
_LOOPS = (ast.For, ast.AsyncFor, ast.While)
_PURE = (ast.Name, ast.Attribute, ast.Subscript, ast.Constant, ast.Tuple, ast.expr_context)
_SCOPES = (*_FUNCTIONS, ast.Lambda, ast.ClassDef, *_COMPREHENSIONS)


class _Gates:
    """Membership tests that guard an update of the same state. See ``gates``."""

    def __init__(self, flow):
        self.flow = flow
        self.parent = {c: n for n in ast.walk(flow.function) for c in ast.iter_child_nodes(n)}
        self.bound = {}                        # node that binds a name -> definition
        for node, name, kind in flow.defs.values():
            self.bound[node] = kind

    def up(self, node):
        while node in self.parent:
            node = self.parent[node]
            yield node

    def scope(self, node):
        return next((n for n in self.up(node) if isinstance(n, _SCOPES)), None)

    def loops(self, node):
        """Loops whose repeated part holds a node, innermost first."""
        path = [node, *self.up(node)]
        return [n for n in path[1:] if isinstance(n, _LOOPS) and not any(x in n.orelse for x in path)
                and not (isinstance(n, (ast.For, ast.AsyncFor)) and n.iter in path)]

    def update(self, node):
        """(state, key, needs a mapping) of an update, or None."""
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.args
                and node.func.attr in ("add", "append", "setdefault")):
            return node.func.value, node.args[0], False
        if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store):
            return node.value, node.slice, True
        return None

    def same(self, test, update, branch, blocks):
        """Do key and state name the same things at the test and at the update?"""
        state, key = test.comparators[0], test.left
        parts = [n for x in (state, key) for n in ast.walk(x)]
        if not all(isinstance(n, _PURE) for n in parts):
            return False                       # A call or an operator may answer differently.
        names = {n.id for n in parts if isinstance(n, ast.Name)}
        again = [n for x in update[:2] for n in ast.walk(x)]
        for n in parts + again:
            if isinstance(n, ast.Name) and n not in self.flow.uses and self.flow.unresolved.get(n) != "outer_name":
                return False
        fragile = names - self.flow.local or any(isinstance(n, (ast.Attribute, ast.Subscript)) for n in parts)
        # Everything that can run after the test and before the update.
        node = update[3]
        path = [node, *self.up(node)]
        statement = next(n for n in path if isinstance(n, ast.stmt))
        at = (statement.lineno, statement.col_offset)
        between = [n for n in ast.walk(branch.test) if n is not test]
        between += [n for s in blocks for n in ast.walk(s)
                    if hasattr(n, "lineno") and (n.lineno, n.col_offset) < at and n not in path]
        between += [n for n in ast.walk(statement) if n is not node]
        for loop in path[:path.index(branch) if branch in path else len(path)]:
            if isinstance(loop, _LOOPS) and any(loop in ast.walk(s) for s in blocks):
                between += [n for n in ast.walk(loop) if n is not node]
        skip = set(parts) | set(again)
        for n in between:
            if n in skip:
                continue
            bound = n.id if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load) else (
                getattr(n, "name", None) or getattr(n, "asname", None) or getattr(n, "rest", None))
            if bound in names or isinstance(n, ast.alias) and n.name.split(".")[0] in names:
                return False
            if fragile and (isinstance(n, (ast.Call, ast.Await, ast.Yield, ast.YieldFrom, ast.With, ast.AsyncWith))
                            or isinstance(n, (ast.Attribute, ast.Subscript)) and not isinstance(n.ctx, ast.Load)):
                return False
        return True

    def effect(self, test, update):
        path = [update[3], *self.up(update[3])]
        branch = next((n for n in self.up(test) if isinstance(n, ast.stmt)), None)
        if not isinstance(branch, ast.If) or test not in ast.walk(branch.test):
            return "unknown"
        block = getattr(self.parent.get(branch), "body", [])
        later = block[block.index(branch) + 1:] if isinstance(block, list) and branch in block else []
        for side, blocks in ((True, branch.body), (False, branch.orelse), (False, later)):
            if not any(n in blocks for n in path):
                continue
            if blocks is later and (branch.orelse or not isinstance(
                    branch.body[-1], (ast.Continue, ast.Return, ast.Raise, ast.Break))):
                return "unknown"
            # Which memberships still allow this side? Other operands stay unknown.
            allowed = [m for m in (False, True) if _value(branch.test, test, m) in (side, None)]
            if len(allowed) == 1 and self.same(test, update, branch, blocks):
                return "keep_seen" if allowed[0] else "keep_unseen"
            return "unknown"
        return "unknown"

    def made(self, node):
        """``call`` for a container built here, ``caller`` for a plain parameter, else None."""
        a = self.flow.function.args
        if isinstance(node, ast.arg):
            if node is a.kwarg:
                return "call"
            plain = a.posonlyargs + a.args
            optional = plain[len(plain) - len(a.defaults):] if a.defaults else []
            optional += [x for x, d in zip(a.kwonlyargs, a.kw_defaults) if d is not None]
            return None if node in optional or node is a.vararg else "caller"
        up = self.parent.get(node)
        target = up.targets if isinstance(up, ast.Assign) else [up.target] if isinstance(up, ast.AnnAssign) else []
        if target != [node]:
            return None
        v = up.value
        fresh = isinstance(v, (ast.Set, ast.Dict, ast.List, ast.SetComp, ast.DictComp, ast.ListComp)) or (
            isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id in _FRESH - self.flow.local)
        return "call" if fresh else None

    def lifetime(self, test):
        """How long the state lives. Only what the text of this function shows."""
        state = test.comparators[0]
        if isinstance(state, ast.Attribute):
            return "object"
        if self.flow.unresolved.get(state) == "outer_name":
            return "outside"
        nodes = [self.flow.defs[d][0] for d in self.flow.uses.get(state, ()) if d != UNBOUND]
        kinds = {self.made(n) for n in nodes}
        if len(kinds) != 1 or None in kinds:
            return "unknown"
        if kinds == {"caller"}:
            return "caller"
        around = [n for n in self.loops(test) if any(n in self.loops(d) for d in nodes)]
        if not around:
            return "call"
        # Rebuilt on every pass: one unconditional statement of the loop body, before the test.
        made = self.parent.get(nodes[0])
        if (len(nodes) == 1 and made in around[0].body
                and (made.lineno, made.col_offset) < (test.lineno, test.col_offset)):
            return "iteration"
        return "unknown"

    def find(self):
        mine = [n for n in ast.walk(self.flow.function) if self.scope(n) is self.flow.function]
        updates = [(*u, n) for n in mine for u in [self.update(n)] if u]
        for test in mine:
            if not (isinstance(test, ast.Compare) and len(test.ops) == 1
                    and isinstance(test.ops[0], (ast.In, ast.NotIn))
                    and isinstance(test.comparators[0], (ast.Name, ast.Attribute))):
                continue
            state, key = test.comparators[0], test.left
            for u in updates:
                if ast.dump(u[0]) == ast.dump(state) and ast.dump(u[1]) == ast.dump(key):
                    yield {"test": test, "update": u[3], "key": key, "state": state,
                           "effect": self.effect(test, u), "state_scope": self.lifetime(test),
                           "in_loop": bool(self.loops(test)), "assumes_mapping": u[2]}


def gates(flow):
    """Every place where membership of a key in a state guards an update of that state.

    A fragment, not a function shape. ``effect`` says whether the update runs for a key
    that was unseen or seen when the test ran. ``state_scope`` says where the state starts:
    ``call`` and ``iteration`` are built afresh, ``caller`` is a parameter without a default,
    ``object`` lives with the object that holds it, ``outside`` is not local. ``unknown`` is
    an answer. With ``assumes_mapping`` the effect holds only if ``state[key]`` is a mapping
    item and not a list position. Tests in nested scopes are not reported.
    """
    return list(_Gates(flow).find())


def functions(tree):
    return [n for n in ast.walk(tree) if isinstance(n, _FUNCTIONS)]


class FlowReader:
    """The first function of a region. Everything else in the region is listed as not read."""

    provider = "ast-baseline"

    def read(self, region, accept=None):
        if accept is not None and VERSION not in accept:
            return _unavailable("reader_version", "incompatible", VERSION)
        if region.task != PROFILE:
            return _unavailable("task_not_read", "unsupported_task", VERSION)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tree = ast.parse(region.text)
            found = [n for n in tree.body if isinstance(n, _FUNCTIONS)]
            if not found:
                return _unavailable("no_function", reader=VERSION)
            flow = Flow(found[0])
            if sum(map(len, flow.uses.values())) * BINDING_BYTES > MAX_RESPONSE:
                raise TooComplex
        except SyntaxError:
            return _unavailable("syntax_error", reader=VERSION)
        except TooComplex:
            return _unavailable("too_complex", reader=VERSION)
        except (RecursionError, ValueError, MemoryError):
            return _unavailable("parse_failed", reader=VERSION)
        at = _Spans(region.text)
        name = lambda kind, node: "%s:%d:%d" % (kind, *at(node))
        bindings = [Binding(name("def", n), "definition", "type", tuple(at(n))) for n, _, _ in flow.defs.values()]
        for use, reach in flow.uses.items():
            span = tuple(at(use))
            bindings.append(Binding(name("use", use), "use", "type", span))
            relation = "reaches_must" if len(reach) == 1 else "reaches_may"
            for d in reach - {UNBOUND}:
                bindings.append(Binding(name("def", flow.defs[d][0]), name("use", use), relation, span))
            for relation, group in (("returned", flow.returns), ("tested", flow.tests)):
                if use in group:
                    bindings.append(Binding(name("use", use), "function", relation, span))
        for target, inputs in flow.sources.items():
            node = flow.defs[target][0]
            for use, step in inputs:
                if use in flow.uses:
                    bindings.append(Binding(name("use", use), name("def", node), "step_" + step, tuple(at(node))))
        order = sorted(set(bindings), key=lambda b: (b.span, b.head, b.relation, b.tail))
        open_ = sorted({"%s:%s" % (why, name("use", n)) for n, why in flow.unresolved.items()}
                       | {"unbound_possible:" + name("use", u) for u, r in flow.uses.items() if UNBOUND in r}
                       | {name("not_read", n) for n in tree.body if n is not found[0]})
        size = sum(len(b.head) + len(b.tail) + len(b.relation) + 60 for b in order) + sum(len(x) + 4 for x in open_)
        if size > MAX_RESPONSE:
            return _unavailable("too_complex", reader=VERSION)
        return ReadResult("ast-baseline", "proposed", "flow_rule", VERSION, None,
                          Reading(region.source, tuple(order), (), tuple(open_)))
