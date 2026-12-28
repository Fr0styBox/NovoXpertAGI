# SPDX-License-Identifier: MIT
"""py.flow/1 reads any function, says what it cannot settle and agrees with the compiler."""
import ast
import contextlib
import io
from pathlib import Path
import sys
import unittest

from adapters.readers.flow import PROFILE, RELATIONS, UNBOUND, VERSION, Flow, FlowReader, functions, gates
from core.orchestration.reader import RESPONSE, Region, check_response
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import flow_check  # noqa: E402


def flow(text):
    return Flow(functions(ast.parse(text))[0])


def reach(text):
    """{(name, line): lines of the definitions that can reach it}, 0 for a parameter, "?" for unbound."""
    f, out = flow(text), {}
    for use, found in f.uses.items():
        out.setdefault((use.id, use.lineno), set()).update(
            "?" if d == UNBOUND else 0 if f.defs[d][2] == "parameter" else d[0] for d in found)
    return out


CONTROL = {
    "branch": ("def f(a):\n    x = 1\n    if a:\n        x = 2\n    return x\n", ("x", 5), {2, 4}),
    "loop": ("def f(a):\n    x = 0\n    for i in a:\n        x = x + i\n    return x\n", ("x", 4), {2, 4}),
    "break": ("def f(a):\n    x = 0\n    while True:\n        x = 1\n        if a: break\n        x = 2\n    return x\n",
              ("x", 7), {4}),
    "loop_else": ("def f(a):\n    x = 0\n    for i in a:\n        x = 1\n        break\n    else:\n        x = 2\n    return x\n",
                  ("x", 8), {4, 7}),
    "handler": ("def f(a):\n    x = 0\n    try:\n        x = a()\n        a()\n    except E:\n        return x\n", ("x", 7), {2, 4}),
    "finally": ("def f(a):\n    x = 0\n    try:\n        return a()\n    finally:\n        a(x)\n", ("x", 6), {2}),
    "with": ("def f(a):\n    x = 0\n    with a:\n        x = 1\n        a()\n    return x\n", ("x", 6), {2, 4}),
    "deleted": ("def f(a):\n    x = 0\n    if a:\n        del x\n    return x\n", ("x", 5), {2, "?"}),
    "exception_name": ("def f(a):\n    e = 0\n    try:\n        a()\n    except E as e:\n        pass\n    return e\n",
                       ("e", 7), {2, "?"}),
    "walrus": ("def f(a):\n    if a and (x := a):\n        return x\n    return x\n", ("x", 4), {2, "?"}),
    "match": ("def f(a):\n    x = 0\n    match a:\n        case [x, 1]:\n            pass\n        case _:\n            x = 3\n    return x\n",
              ("x", 8), {4, 7}),
    "continue": ("def f(a):\n    x = 0\n    for i in a:\n        x = 1\n        if i: continue\n        x = 2\n    return x\n",
                 ("x", 7), {2, 4, 6}),
    "comprehension_total": ("def f(a):\n    t = 0\n    r = [\n        (t := t + i)\n        for i in a]\n    return r\n",
                            ("t", 4), {2, 4}),
    "with_exit_raises": ("def f(a):\n    x = 0\n    try:\n        with a:\n            x = 1\n    except E:\n        return x\n",
                         ("x", 7), {2, 5}),
    "return_in_with": ("def f(a):\n    x = 0\n    try:\n        with a:\n            return (x := 1)\n    except E:\n        return x\n",
                       ("x", 7), {2, 5}),
    "finally_raises": ("def f(a):\n    x = 0\n    try:\n        try:\n            return (x := 1)\n        finally:\n            a()\n"
                       "    except E:\n        return x\n", ("x", 9), {2, 5}),
    "handler_raises": ("def f(a):\n    x = 0\n    try:\n        try:\n            a()\n        except E:\n            x = 1\n"
                       "            a()\n    except E:\n        return x\n", ("x", 10), {2, 7}),
    "chained_comparison": ("def f(a):\n    x = 0\n    if a < 5 < (x := 9): pass\n    return x\n", ("x", 4), {2, 3}),
    "conditional": ("def f(a):\n    x = 0\n    a((x := 1) if a else 2)\n    return x\n", ("x", 4), {2, 3}),
    "pattern_value": ("def f(a, K):\n    for i in a:\n        match i:\n            case K.X: pass\n        K = i\n",
                      ("K", 4), {0, 5}),
    "or_pattern": ("def f(a):\n    match a:\n        case ((1, x) |\n              (x, 2)):\n            return x\n", ("x", 5), {3, 4}),
    "failed_guard": ("def f(a):\n    x = 0\n    match a:\n        case [x] if a: return\n    return x\n", ("x", 5), {2, 4}),
    "except_star": ("def f(a):\n    x = 0\n    try:\n        a()\n    except* E:\n        x = 1\n    except* G:\n        a(x)\n",
                    ("x", 8), {2, 6}),
    "half_unpacked": ("def f(a):\n    x = 0\n    try:\n        x, (y, z) = a\n    except E:\n        return x\n", ("x", 6), {2, 4}),
    "failed_assert": ("def f(a):\n    x = 0\n    try:\n        assert (x := a)\n    except E:\n        return x\n", ("x", 6), {2, 4}),
    "nested_del": ("def f(a):\n    b = c = a\n    del (a, (b, c))\n    return b\n", ("b", 4), {"?"}),
    "augmented": ("def f(a):\n    x = 0\n    x += a\n    return x\n", ("x", 3), {2}),
    "comprehension_scope": ("def f(a):\n    x = 0\n    [x for x in a]\n    return x\n", ("x", 4), {2}),
}
if sys.version_info < (3, 11):
    del CONTROL["except_star"]


# The reader may be wider than the compiler, never narrower. These are the known wider answers here.
WIDER = {("with", "x"): 1,           # The context manager might suppress an exception.
         ("walrus", "x"): 1,         # Conditions are not correlated with what they bind.
         ("return_in_with", "x"): 1,
         ("finally_raises", "x"): 1, ("failed_assert", "x"): 1}   # The first store cannot fail.


class Reach(unittest.TestCase):
    def test_control_flow(self):
        for name, (text, use, want) in CONTROL.items():
            with self.subTest(name=name):
                self.assertEqual(reach(text)[use], want)

    @unittest.skipUnless(flow_check.SUPPORTED, "the oracle reads CPython 3.13 bytecode")
    def test_every_control_case_agrees_with_the_compiler(self):
        for name, (text, _, _) in CONTROL.items():
            _, a, b, declared = flow_check.check(text)
            with self.subTest(name=name):
                self.assertEqual(set(a), set(b))
                self.assertFalse([k for k in declared if k.startswith("open:")])
                for use in b:
                    self.assertLessEqual(b[use], a[use], use)
                    self.assertLessEqual(len(a[use]) - len(b[use]), WIDER.get((name, use[0]), 0), use)

    @unittest.skipUnless(flow_check.SUPPORTED, "the oracle reads CPython 3.13 bytecode")
    def test_real_and_random_functions_never_miss_a_definition(self):
        for arguments in (["--functions", "150", "--seed", "7"], ["--fuzz", "120", "--seed", "7"]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(flow_check.main([*arguments, "--strict", "--show", "3"]), 0, out.getvalue())
            self.assertRegex(out.getvalue(), r'"agree": \d{3}')

    def test_the_comparison_can_fail(self):
        for x, y, want in (({1}, {1}, "agree"), ({1, 2}, {1}, "wider"), ({1}, {1, 2}, "narrower"),
                           ({1, 3}, {1, 2}, "different"), (None, {1}, "missing"), ({1}, None, "extra")):
            self.assertEqual(flow_check.classify(x, y), want)


class Honesty(unittest.TestCase):
    def reasons(self, text):
        return set(flow(text).unresolved.values())

    def test_what_syntax_cannot_settle_is_listed(self):
        self.assertIn("outer_name", self.reasons("def f(a):\n    return helper(a)\n"))
        self.assertIn("captured", self.reasons("def f(a):\n    return lambda: a\n"))
        self.assertIn("dynamic_names", self.reasons("def f(a):\n    exec(a)\n"))
        self.assertIn("implicit_receiver", self.reasons("def f(self):\n    super().g()\n"))
        text = "def f(a):\n    x = a\n    def g():\n        nonlocal x\n        x = 1\n    g()\n    return x\n"
        self.assertIn("rebound_in_closure", self.reasons(text))
        self.assertNotIn(("x", 7), reach(text))

    def test_a_name_bound_at_an_unknown_time_is_never_claimed(self):
        text = "def f(a):\n    x = None\n    if any((x := r) for r in a):\n        return x\n"
        self.assertNotIn(("x", 4), reach(text))
        self.assertIn("rebound_in_closure", self.reasons(text))

    def test_nothing_is_left_out_in_silence(self):
        for text, reason in (("def f(a):\n    def g(x: a): pass\n", "annotation"),
                             ("def f(a):\n    return 1\n    a()\n", "not_analysed"),
                             ("def f(o, v):\n    o.x = v\n", "object_write"),
                             ("def f(a):\n    return lambda: eval('a')\n", "dynamic_names"),
                             ("def f():\n    global g\n    del g\n", "outer_scope"),
                             ("def f(a):\n    [i for i in a]\n    return i\n", "outer_name")):
            self.assertIn(reason, self.reasons(text), text)
        self.assertIn(("d", 2), reach("def f(a, d):\n    return [1 for d[0] in a]\n"))
        for text in ("def f(a, b):\n    def g(x=a): pass\n", "def f(a, b):\n    class C(a): pass\n",
                     "def f(a, b):\n    @a\n    def g(): pass\n"):
            self.assertIn("a", {name for name, _ in reach(text)}, text)

    def test_steps_name_the_least_transparent_operation(self):
        f = flow("def f(row):\n    a = row\n    b = a['id']\n    c = b.strip()\n    d = (c, a)\n    e = c + a\n    return e\n")
        steps = {(a[4], step, b[4]) for a, step, b in f.edges()}
        self.assertEqual(steps, {("row", "alias", "a"), ("a", "project", "b"), ("b", "call", "c"), ("c", "collect", "d"),
                                 ("a", "collect", "d"), ("c", "operate", "e"), ("a", "operate", "e")})
        self.assertEqual(f.depth(), 4)

    def test_other_steps_and_roles(self):
        def steps(body):
            return {(a[4], step, b[4]) for a, step, b in flow("def f(a, b):\n" + body).edges()}
        self.assertEqual(steps("    for x in a: pass\n    y, z = b\n"),
                         {("a", "element", "x"), ("b", "element", "y"), ("b", "element", "z")})
        self.assertEqual(steps("    x = yield a\n    y = [b for q in x]\n"),
                         {("a", "call", "x"), ("b", "collect", "y"), ("x", "collect", "y")})
        f = flow("def f(a, b):\n    if a: return b\n")
        self.assertEqual(({n.id for n in f.tests}, {n.id for n in f.returns}), ({"a"}, {"b"}))

    def test_a_cycle_counts_once_and_deep_chains_terminate(self):
        self.assertEqual(flow("def f(a):\n    x = a\n    while a:\n        x = x + 1\n    return x\n").depth(), 2)
        body = "".join("    v%d = v%d\n" % (i + 1, i) for i in range(1500))
        self.assertEqual(flow("def f(v0):\n" + body + "    return v1500\n").depth(), 1500)


class Port(unittest.TestCase):
    def test_reading_passes_the_reader_contract(self):
        text = "def f(rows, \u0633):\n    x = \u0633\n    for r in rows:\n        x = r['id']\n    return x\n"
        region = Region("s", text, PROFILE)
        result = FlowReader().read(region)
        self.assertTrue(result.usable)
        self.assertEqual((result.provider, result.reader), ("ast-baseline", VERSION))
        raw = {"schema": RESPONSE, "status": "proposed", "reason": "flow_rule", "reader": {"version": VERSION},
               "reading": {"source": "s", "bindings": [dict(head=b.head, tail=b.tail, relation=b.relation, span=list(b.span))
                                                       for b in result.reading.bindings],
                           "alternatives": [], "unresolved": list(result.reading.unresolved)}}
        self.assertEqual(check_response(raw, region, None, "ast-baseline").reading, result.reading)
        self.assertTrue({b.relation for b in result.reading.bindings} <= RELATIONS | {"type"})
        used = {text[b.span[0]:b.span[1]] for b in result.reading.bindings if b.tail == "use"}
        self.assertEqual(used, {"rows", "\u0633", "r", "x"})
        self.assertLessEqual({"reaches_may", "reaches_must", "returned", "step_alias", "step_project", "step_element"},
                             {b.relation for b in result.reading.bindings})

    def test_what_is_not_read_or_unbound_is_listed(self):
        reading = FlowReader().read(Region("s", "def f(a):\n    if a: x = 1\n    return x\ndef g(): pass\n", PROFILE)).reading
        self.assertEqual({u.split(":")[0] for u in reading.unresolved}, {"unbound_possible", "not_read"})

    def test_fixed_limits_refuse_instead_of_hanging(self):
        wide = "def f(a):\n" + "    if a: x = 1\n" * 300 + "    g(x)\n" * 300
        nest = "".join("    " * (i + 1) + "try: a()\n" + "    " * (i + 1) + "finally:\n" for i in range(18))
        for text in (wide, "def f(a):\n" + nest + "    " * 19 + "a()\n"):
            self.assertEqual(FlowReader().read(Region("s", text, PROFILE)).reason, "too_complex")
        self.assertEqual(FlowReader().read(Region("s", "def f(a):\n    return " + "-" * 5000 + "a\n", PROFILE)).reason,
                         "parse_failed")

    def test_refusals_are_precise(self):
        for text, reason in (("def f(:\n", "syntax_error"), ("x = 1\n", "no_function")):
            self.assertEqual(FlowReader().read(Region("s", text, PROFILE)).reason, reason)
        self.assertEqual(FlowReader().read(Region("s", "x", "other")).status, "unsupported_task")
        self.assertEqual(FlowReader().read(Region("s", "x", PROFILE), ["y"]).status, "incompatible")


class Gates(unittest.TestCase):
    def one(self, text):
        found = gates(flow(text))
        self.assertEqual(len(found), 1, text)
        return found[0]["effect"], found[0]["state_scope"]

    def body(self, inner, before="    seen = set()\n"):
        return "def f(rows, given, ready):\n" + before + "    for r in rows:\n        k = r.id\n" + inner

    def test_effect_does_not_depend_on_the_surrounding_shape(self):
        add = "            seen.add(k)\n"
        for inner, effect in (
                ("        if k not in seen:\n" + add, "keep_unseen"), ("        if k in seen:\n" + add, "keep_seen"),
                ("        if k in seen:\n            continue\n        seen.add(k)\n", "keep_unseen"),
                ("        if k not in seen:\n            continue\n        seen.add(k)\n", "keep_seen"),
                ("        if not (k not in seen):\n            pass\n        else:\n" + add, "keep_unseen"),
                ("        if ready and k not in seen:\n            if r:\n                seen.add(k)\n", "keep_unseen"),
                ("        if ready or k not in seen:\n" + add, "unknown"),
                ("        if (k in seen) is False:\n" + add, "keep_unseen"),
                ("        if k not in seen:\n            pass\n        seen.add(k)\n", "unknown"),
                ("        if k not in seen:\n            k = r.other\n" + add, "unknown"),
                ("        if k in seen: return\n        seen.add(k)\n", "keep_unseen"),
                ("        if k in seen: return\n        else: pass\n        seen.add(k)\n", "unknown"),
                ("        if k not in seen:\n            pass\n        else:\n" + add, "keep_seen"),
                ("        seen.add(k)\n        if k not in seen: continue\n", "unknown"),
                ("        if k not in seen:\n            seen = set()\n" + add, "unknown"),
                ("        if k not in seen:\n            while ready(k):\n                seen.add(k)\n                k = 1\n", "unknown"),
                ("        if k not in seen and (k := r):\n" + add, "unknown")):
            with self.subTest(inner=inner):
                found = self.one(self.body(inner))
                self.assertEqual(found[0], effect)
                self.assertIn(found[1], ("call", "unknown") if effect == "unknown" else ("call",))

    def test_an_expression_that_may_change_settles_nothing(self):
        for text in ("def f(q, seen):\n    if q.pop() not in seen:\n        seen.add(q.pop())\n",
                     "def f(r, seen):\n    if r.id not in seen:\n        r.id = 5\n        seen.add(r.id)\n",
                     "def f(s, seen, x):\n    if x[s.i] not in seen:\n        s.i += 1\n        seen.add(x[s.i])\n",
                     "def f(seen, g):\n    global k\n    if k not in seen:\n        k = g()\n        seen.add(k)\n",
                     "def f(seen, g):\n    if K not in seen:\n        g()\n        seen.add(K)\n",
                     "def f(r, o, k):\n    if k not in r.seen:\n        r = o\n        r.seen.add(k)\n"):
            self.assertEqual(self.one(text)[0], "unknown", text)
        self.assertEqual(self.one("def f(r, seen):\n    if r.id not in seen:\n        x = 1\n        seen.add(r.id)\n")[0],
                         "keep_unseen")

    def test_other_updates_and_nested_scopes(self):
        def found(text):
            return [(g["effect"], g["assumes_mapping"], g["in_loop"]) for g in gates(flow(text))]
        self.assertEqual(found("def f(d, k, v):\n    if k not in d: d[k] = v\n"), [("keep_unseen", True, False)])
        self.assertEqual(found("def f(d, k):\n    if k not in d: d.append(k)\n"), [("keep_unseen", False, False)])
        self.assertEqual(found("def f(d, a):\n    for k in a:\n        if k not in d: d.add(k)\n"), [("keep_unseen", False, True)])
        self.assertEqual(found("def f(d, a, k):\n    for i in a: pass\n    else:\n        if k not in d: d.add(k)\n"),
                         [("keep_unseen", False, False)])
        self.assertEqual(found("def f(d):\n    if 'x' not in d:\n        return lambda: d.append('x')\n"), [])

    def test_lifetime_comes_from_where_the_state_is_made(self):
        gate = "        if k not in %s:\n            %s.add(k)\n"
        for state, before, want in (("given", "", "caller"), ("CACHE", "", "outside"), ("r.seen", "", "object"),
                                    ("seen", "    seen = set()\n", "call"), ("seen", "    seen = given\n", "unknown"),
                                    ("seen", "    seen = CACHE\n", "unknown"), ("seen", "    seen = given.x\n", "unknown"),
                                    ("seen", "    from m import seen\n", "unknown"),
                                    ("seen", "    seen = set()\n    seen |= given\n", "unknown"),
                                    ("seen", "    set = given\n    seen = set()\n", "unknown"),
                                    ("seen", "    seen = given\n    if ready: seen = set()\n", "unknown")):
            self.assertEqual(self.one(self.body(gate % (state, state), before))[1], want, before)
        self.assertEqual(self.one(self.body("        seen = set()\n" + gate % ("seen", "seen"), ""))[1], "iteration")
        late = self.body("        if k is None: seen = set()\n" + gate % ("seen", "seen"))
        self.assertEqual(self.one(late)[1], "unknown")
        outer = ("def f(groups):\n    for g in groups:\n        seen = set()\n        for k in g:\n"
                 "            if k not in seen: seen.add(k)\n")
        self.assertEqual(self.one(outer)[1], "iteration")
        for text, want in (("def f(k, seen=set()):\n    if k not in seen: seen.add(k)\n", "unknown"),
                           ("def f(k, *, seen=set()):\n    if k not in seen: seen.add(k)\n", "unknown"),
                           ("def f(k, *, seen):\n    if k not in seen: seen.add(k)\n", "caller"),
                           ("def f(k, **seen):\n    if k not in seen: seen[k] = 1\n", "call")):
            self.assertEqual(self.one(text)[1], want, text)


if __name__ == "__main__":
    unittest.main()
