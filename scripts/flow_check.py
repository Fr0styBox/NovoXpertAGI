# SPDX-License-Identifier: MIT
"""Check the flow reader against the compiler. Code is compiled to bytecode and never run.

The oracle computes reaching definitions over CPython bytecode and its exception table and
shares no code with the reader. Before compiling, every name, statement and pattern gets a
line number of its own, so each occurrence is compared by itself. It needs CPython 3.13.

It checks which definitions reach a use. It does not check value steps, gates, or uses
inside nested functions, lambdas and generator expressions.

  python -B scripts/flow_check.py --functions 2000 --seed 1
  python -B scripts/flow_check.py --fuzz 2000 --seed 1
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
import dis
import json
from pathlib import Path
import random
import sys
import sysconfig
import textwrap
import time
import types
import warnings

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adapters.readers.flow import UNBOUND, Flow, functions, gates  # noqa: E402

DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)

QUIET = {"STORE_FAST", "LOAD_FAST", "LOAD_CONST", "NOP", "RESUME", "POP_TOP", "PUSH_NULL", "COPY", "SWAP",
         "JUMP_FORWARD", "JUMP_BACKWARD", "JUMP_BACKWARD_NO_INTERRUPT", "POP_JUMP_IF_FALSE", "POP_JUMP_IF_TRUE",
         "POP_JUMP_IF_NONE", "POP_JUMP_IF_NOT_NONE", "STORE_FAST_STORE_FAST", "STORE_FAST_LOAD_FAST",
         "LOAD_FAST_LOAD_FAST", "LOAD_FAST_AND_CLEAR", "POP_EXCEPT", "PUSH_EXC_INFO", "RETURN_VALUE",
         "RETURN_CONST", "STORE_DEREF", "MAKE_CELL", "COPY_FREE_VARS", "CACHE", "EXTENDED_ARG", "NOT_TAKEN"}
SUPPORTED = sys.implementation.name == "cpython" and sys.version_info[:2] == (3, 13)
BASE = 1_000_000       # Lines from here on were assigned by ``number`` and name one node.
LEAVE = {"RETURN_VALUE", "RETURN_CONST", "RAISE_VARARGS", "RERAISE"}


def accesses(ins, cells=()):
    """(is_store, name) in execution order for one instruction."""
    op, v = ins.opname, ins.argval
    if op in ("LOAD_FAST_LOAD_FAST", "STORE_FAST_STORE_FAST", "STORE_FAST_LOAD_FAST"):
        first, second = v
        return [(op.startswith("STORE"), first), (op == "STORE_FAST_STORE_FAST", second)]
    if op == "LOAD_FAST" and v in cells:
        return []                                  # Building a closure, not reading the value.
    if op in ("LOAD_FAST", "LOAD_FAST_CHECK", "LOAD_DEREF"):
        return [(False, v)]
    if op in ("STORE_FAST", "STORE_DEREF"):
        return [(True, v)]
    if op in ("DELETE_FAST", "DELETE_DEREF", "LOAD_FAST_AND_CLEAR"):
        return [(None, v)]
    return []


def number(tree):
    """Give every node that can bind or read a name its own line."""
    line = BASE
    for n in ast.walk(tree):
        if isinstance(n, (ast.Name, ast.stmt, ast.alias, ast.ExceptHandler, ast.pattern, ast.arg)):
            line += 1
            n.lineno = n.end_lineno = line
            n.col_offset, n.end_col_offset = 0, 1
    return tree


def oracle(code, stores):
    """(name, line of the use) -> lines of definitions, 0 for a parameter, None for unbound.

    ``stores`` holds the lines on which the source binds each name. A store elsewhere is the
    compiler's own: it restores a name that an inlined comprehension had hidden.
    """
    book = dis.Bytecode(code)
    ins = list(book)
    index = {x.offset: i for i, x in enumerate(ins)}
    cells = set(code.co_cellvars) | set(code.co_freevars)
    count = code.co_argcount + code.co_kwonlyargcount + bool(code.co_flags & 4) + bool(code.co_flags & 8)
    start = {n: frozenset({0}) for n in code.co_varnames[:count]}
    states, todo, found = {0: start}, [0], defaultdict(set)
    # ``except E as e`` ends with e = None; del e, which no source line says.
    hidden = {j for i in range(1, len(ins) - 1) for j in (i, i + 1)
              if ins[i - 1].opname == "LOAD_CONST" and ins[i - 1].argval is None
              and ins[i].opname in ("STORE_FAST", "STORE_DEREF") and ins[i + 1].argval == ins[i].argval
              and ins[i + 1].opname in ("DELETE_FAST", "DELETE_DEREF")}

    def push(i, state):
        old = states.get(i)
        new = state if old is None else {n: old.get(n, frozenset({None})) | state.get(n, frozenset({None}))
                                         for n in set(old) | set(state)}
        if new != old:
            states[i] = new
            todo.append(i)

    def after(i, state, use=None):
        x = ins[i]
        for store, name in accesses(x, cells):
            line = x.positions.lineno
            if store is False:
                if use:
                    use(name, line, state.get(name, {None}))
            elif x.opname == "LOAD_FAST_AND_CLEAR":
                state = {**state, "saved " + name: state.get(name, frozenset({None})), name: frozenset({None})}
            elif store is None:
                state = {**state, name: frozenset({None})}
            elif line in stores.get(name, ()) or i in hidden:
                state = {**state, name: frozenset({line})}
            else:
                state = {**state, name: state.get("saved " + name, frozenset({None}))}
        return state
    table = list(book.exception_entries)
    while todo:
        i = todo.pop()
        x, state = ins[i], states[i]
        if x.opname not in QUIET and i not in hidden:
            for e in table:
                if e.start <= x.offset < e.end:
                    push(index[e.target], state)
                    break
        state = after(i, state)
        if x.opname not in LEAVE and not x.opname.startswith(("JUMP_FORWARD", "JUMP_BACKWARD")) and i + 1 < len(ins):
            push(i + 1, state)
        if x.opcode in dis.hasjump:
            push(index[x.argval], state)
    for i, state in states.items():
        after(i, state, lambda name, line, reach: found[name, line].update(reach))
    return dict(found)


def layout(node):
    """Lines that bind each name, and lines of names that belong to a comprehension."""
    stores, inner = defaultdict(set), set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            stores[n.id].add(n.lineno)
        elif isinstance(n, ast.alias):
            pass
        elif isinstance(getattr(n, "name", None), str) and hasattr(n, "lineno"):
            stores[n.name].add(n.lineno)
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                stores[(a.asname or a.name).split(".")[0]].add(n.lineno)
        if isinstance(n, ast.match_case):              # Captures are stored for a case as a whole.
            for p in ast.walk(n.pattern):
                for name in (getattr(p, "name", None), getattr(p, "rest", None)):
                    if isinstance(name, str):
                        stores[name] |= {q.lineno for q in ast.walk(n.pattern) if isinstance(q, ast.pattern)}
        if isinstance(n, (*DEFS, ast.ClassDef)) and n.decorator_list:
            stores[n.name].add(n.decorator_list[0].lineno)
        if isinstance(n, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            own = {t.id for g in n.generators for t in ast.walk(g.target)
                   if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store)}
            first = set(ast.walk(n.generators[0].iter))
            inner |= {t.lineno for t in ast.walk(n) if isinstance(t, ast.Name) and t.id in own and t not in first}
    return stores, inner


def compare(node, code):
    """Reader and compiler answers per occurrence, for a function numbered by ``number``."""
    flow = Flow(node)
    stores, inner = layout(node)
    alias = {}                                          # line of a definition -> comparable line
    for n in ast.walk(node):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            alias.update({a.lineno: n.lineno for a in n.names})
        elif isinstance(n, ast.match_case):
            alias.update({p.lineno: n.pattern.lineno for p in ast.walk(n.pattern) if isinstance(p, ast.pattern)})
        elif isinstance(n, (*DEFS, ast.ClassDef)) and n.decorator_list and n is not node:
            alias[n.decorator_list[0].lineno] = n.lineno
    a = {(u.id, u.lineno): {None if d == UNBOUND else 0 if flow.defs[d][2] == "parameter" else
                            alias.get(d[0], d[0]) for d in reach} for u, reach in flow.uses.items()}
    open_ = {n.lineno: why for n, why in flow.unresolved.items() if hasattr(n, "lineno")}
    free, b, declared = set(code.co_freevars), {}, Counter()
    for (name, line), reach in oracle(code, stores).items():
        if line is None or line < BASE:
            declared["compiler_only"] += 1               # No name in the source, as in super().
        elif line in inner or name in free:
            declared["other_scope"] += 1
        else:
            plain = name
            if name.startswith("_") and "__" in name[1:] and (name, line) not in a:
                plain = name[name.index("__", 1):]       # Private names of a class are rewritten.
            key = (plain, line)
            if key not in a and line in open_:
                declared["open:" + open_[line]] += 1     # The reader says it does not know.
            else:
                b[key] = {alias.get(d, d) if d else d for d in reach}
    return flow, a, b, declared


def code_objects(code, out):
    for c in code.co_consts:
        if isinstance(c, types.CodeType):
            out[c.co_firstlineno, c.co_name].append(c)
            code_objects(c, out)
    return out


def first_line(node):
    """The line a code object reports: that of the first decorator, whose name comes first."""
    if not node.decorator_list:
        return node.lineno
    return node.decorator_list[0].lineno


def check(text):
    """Compare the first function of a text. Used by tests and by the fuzzer."""
    tree = number(ast.parse(text))
    table = code_objects(compile(tree, "<text>", "exec", dont_inherit=True, optimize=0), defaultdict(list))
    node = functions(tree)[0]
    return compare(node, table[first_line(node), node.name][0])


def classify(x, y):
    """Reader answer x against compiler answer y."""
    if x == y:
        return "agree"
    if x is None:
        return "missing"
    if y is None:
        return "extra"
    return "wider" if x > y else "narrower" if x < y else "different"


class Fuzz:
    """Random functions over a few names and every statement that binds or jumps."""

    def __init__(self, seed):
        self.r = random.Random(seed)

    def name(self):
        return self.r.choice("abcd")

    def expr(self, deep=2):
        r = self.r
        if deep == 0 or r.random() < 0.35:
            return self.name()
        e, n = (lambda: self.expr(deep - 1)), self.name()
        return r.choice([
            lambda: "g(%s)" % e(), lambda: "(%s, %s)" % (e(), e()), lambda: "(%s := %s)" % (n, e()),
            lambda: "(%s and %s)" % (e(), e()), lambda: "(%s if %s else %s)" % (e(), e(), e()),
            lambda: "(%s < %s < %s)" % (e(), e(), e()), lambda: "[(%s := %s) for z in %s]" % (n, e(), self.name()),
            lambda: "[z for z in %s if %s]" % (self.name(), e()), lambda: "%s.x" % e(), lambda: "%s[%s]" % (e(), e()),
            lambda: "[(z, w) for z in %s for w in z if (%s := w)]" % (self.name(), n)])()

    def target(self):
        return self.r.choice([self.name(), self.name(), self.name() + ".x", "%s, (%s, *%s)" % tuple("abc"),
                              self.name() + "[%s]" % self.name()])

    def block(self, deep, loop, pad):
        out = "".join(self.statement(deep, loop, pad) for _ in range(self.r.randint(1, 3)))
        return out

    def statement(self, deep, loop, pad):
        r, p, q = self.r, pad, pad + "    "
        simple = [lambda: p + "%s = %s\n" % (self.target(), self.expr()), lambda: p + "g(%s)\n" % self.expr(),
                  lambda: p + "%s += %s\n" % (self.name(), self.expr()), lambda: p + "del %s\n" % self.name(),
                  lambda: p + "assert %s, %s\n" % (self.expr(), self.expr()),
                  lambda: p + "import %s\n" % self.name()]
        if r.random() < 0.12:
            simple = [lambda: p + "return %s\n" % self.expr(), lambda: p + "raise %s\n" % self.expr()]
            if loop:
                simple += [lambda: p + "break\n", lambda: p + "continue\n"] * 2
        if deep == 0 or r.random() < 0.45:
            return r.choice(simple)()
        body = lambda l=loop: self.block(deep - 1, l, q)
        more = lambda word: p + word + ":\n" + body() if r.random() < 0.4 else ""

        def attempt():
            kind = r.choice(["except", "except", "except*"])
            jump = False if kind == "except*" else loop
            clauses = "".join(p + "%s E%d%s:\n" % (kind, i, r.choice(["", " as " + self.name()]))
                              + self.block(deep - 1, jump, q).replace("return", "g,")
                              for i in range(r.randint(0, 2)))
            last = p + "finally:\n" + body() if not clauses or r.random() < 0.4 else ""
            return p + "try:\n" + body() + clauses + (more("else") if clauses else "") + last
        return r.choice([
            lambda: p + "if %s:\n" % self.expr() + body() + more("else"),
            lambda: p + "while %s:\n" % self.expr() + body(True) + more("else"),
            lambda: p + "for %s in %s:\n" % (self.target(), self.expr()) + body(True) + more("else"),
            lambda: p + "with %s as %s:\n" % (self.expr(), self.name()) + body(), attempt, attempt,
            lambda: p + "match %s:\n" % self.expr() + q + "case [%s, 1] | (1, %s) if %s:\n" % (("a",) * 2 + (self.expr(),))
            + textwrap.indent(self.block(deep - 1, loop, q), "    ") + q + "case K.X | {1: b}:\n".replace(" | {1: b}", "")
            + textwrap.indent(self.block(deep - 1, loop, q), "    ")])()

    def program(self):
        while True:
            text = "def f(a, b):\n" + self.block(3, False, "    ") + "    return a, b, c, d\n"
            if not 80 < len(text) < 1100:
                continue
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    compile(text, "<fuzz>", "exec", dont_inherit=True)
                return text
            except SyntaxError:
                continue


def corpus(seed, limit, root):
    skip = {"site-packages", "test", "tests", "idlelib", "__pycache__", "lib2to3"}
    files = sorted(p for p in root.rglob("*.py") if not skip & set(p.relative_to(root).parts))
    random.Random(seed).shuffle(files)
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tree = number(ast.parse(text))
                code = compile(tree, "<text>", "exec", dont_inherit=True, optimize=0)
        except (SyntaxError, UnicodeError, ValueError):
            continue
        table = code_objects(code, defaultdict(list))
        for node in functions(tree):
            match = table.get((first_line(node), node.name), [])
            if len(match) == 1:
                yield path.name, node, match[0]
                limit -= 1
                if not limit:
                    return


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--functions", type=int, default=1000)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--fuzz", type=int, default=0, help="check this many random functions instead")
    p.add_argument("--show", type=int, default=0)
    p.add_argument("--gates", action="store_true", help="print every gate found")
    p.add_argument("--root", type=Path, default=None, help="another source folder; default: standard library")
    p.add_argument("--strict", action="store_true", help="fail on any narrower, different or missing answer")
    a = p.parse_args(argv)
    if not SUPPORTED:
        print("This check reads the bytecode of CPython 3.13 only.")
        return 2
    c, depth, began = Counter(), Counter(), time.monotonic()
    if a.fuzz:
        source, texts = Fuzz(a.seed), {}
        def programs():
            for i in range(a.fuzz):
                texts[i] = source.program()
                tree = number(ast.parse(texts[i]))
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    table = code_objects(compile(tree, "<fuzz>", "exec", dont_inherit=True), defaultdict(list))
                yield str(i), tree.body[0], table[tree.body[0].lineno, "f"][0]
        items = programs()
    else:
        items = corpus(a.seed, a.functions, a.root or Path(sysconfig.get_path("stdlib")))
    for name, node, code in items:
        c["functions"] += 1
        try:
            flow, x, y, declared = compare(node, code)
        except Exception as exc:
            c["crashed:" + type(exc).__name__] += 1
            if a.show:
                print("CRASH", name, node.name, node.lineno, repr(exc))
            continue
        c["read"] += 1
        c.update(declared)
        c["with_flow_relation"] += bool(flow.uses)
        c["uses_resolved"] += len(flow.uses)
        c["uses_one_definition"] += sum(len(r) == 1 for r in flow.uses.values())
        c["steps"] += len(flow.edges())
        for why in flow.unresolved.values():
            c["unresolved:" + why] += 1
        for g in gates(flow):
            c["gates"] += 1
            c["gate_effect:" + g["effect"]] += 1
            c["gate_state:" + g["state_scope"]] += 1
            if a.gates:
                print("GATE", name, node.name, node.lineno, ast.unparse(g["test"]), "|", ast.unparse(g["update"]),
                      g["effect"], g["state_scope"])
        d = flow.depth()
        for k in (2, 4, 8, 12, 16):
            depth[k] += d >= k
        depth["max"] = max(depth["max"], d)
        same = True
        for key in set(x) | set(y):
            c["compared"] += 1
            answer = classify(x.get(key), y.get(key))
            c[answer] += 1
            if answer != "agree":
                same = False
                if a.show > 0 and (answer != "wider" or not a.fuzz) and answer != "extra":
                    a.show -= 1
                    print(answer, name, node.name, key, "reader", x.get(key), "compiler", y.get(key))
                    if a.fuzz:
                        print(ast.unparse(number(ast.parse(texts[int(name)]))))
        c["functions_fully_agreeing"] += same
    share = c["agree"] / max(1, c["compared"])
    print(json.dumps({"python": sys.version.split()[0], "seed": a.seed, "counts": dict(sorted(c.items())),
                      "agreement": round(share, 5), "chain_depth_at_least": {str(k): v for k, v in depth.items()},
                      "seconds": round(time.monotonic() - began, 1)}, indent=1))
    bad = c["narrower"] + c["different"] + c["missing"] + sum(v for k, v in c.items() if k.startswith("crashed"))
    return 1 if a.strict and bad else 0


if __name__ == "__main__":
    sys.exit(main())
