"""Opt-in proof that a reported unlinked loop index is unused. Parser-based verification, credited to the parser."""
import ast, hashlib
from dataclasses import replace
from core.orchestration.profile import _structure, Refused

ALLOWED = (ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Assign, ast.Name, ast.Store, ast.Load, ast.Call,
           ast.List, ast.Tuple, ast.For, ast.If, ast.Compare, ast.In, ast.NotIn, ast.UnaryOp, ast.Not, ast.Expr,
           ast.Attribute, ast.Subscript, ast.Constant, ast.Continue, ast.Return)

class Decline(ValueError):
    pass

def need(ok, why):
    if not ok: raise Decline(why)

def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def prove(text, reading):
    """Return a proof record, or raise Decline with the reason."""
    entries = [u for u in reading.unresolved if u.startswith("unlinked:position:")]
    need(len(entries) == 1, "no_single_position_diagnostic")
    need(not reading.alternatives, "alternatives")
    span = tuple(int(x) for x in entries[0].split(":")[2:])
    types = [b for b in reading.bindings if b.relation == "type" and b.tail == "position"]
    need(len(types) == 1 and tuple(types[0].span) == span, "position_mention")
    need(not any(types[0].head in (b.head, b.tail) for b in reading.bindings if b.relation != "type"), "position_is_linked")
    try: _structure(reading.bindings, text)
    except Refused as exc: raise Decline("required_structure:" + str(exc))
    try: tree = ast.parse(text)
    except SyntaxError: raise Decline("incomplete_scope")
    need(len(tree.body) == 1 and isinstance(tree.body[0], ast.FunctionDef), "incomplete_scope")
    fn = tree.body[0]
    need(all(isinstance(n, ALLOWED) for n in ast.walk(tree)), "unsupported_construct")
    a = fn.args
    need(not fn.decorator_list and fn.returns is None and len(a.args) == 1 and not (a.posonlyargs or a.kwonlyargs or a.vararg or a.kwarg or a.defaults), "signature")
    loops = [s for s in fn.body if isinstance(s, ast.For)]
    need(len(loops) == 1 and len([n for n in ast.walk(fn) if isinstance(n, ast.For)]) == 1 and isinstance(fn.body[-1], ast.Return), "shape")
    loop = loops[0]
    need(isinstance(loop.iter, ast.Call) and isinstance(loop.iter.func, ast.Name) and loop.iter.func.id == "enumerate"
         and len(loop.iter.args) == 1 and not loop.iter.keywords and isinstance(loop.iter.args[0], ast.Name)
         and loop.iter.args[0].id == a.args[0].arg and not loop.orelse, "not_plain_enumerate")
    need(isinstance(loop.target, ast.Tuple) and len(loop.target.elts) == 2 and all(isinstance(e, ast.Name) for e in loop.target.elts), "loop_target")
    index = loop.target.elts[0]
    lines = text.splitlines(keepends=True)
    start = sum(map(len, lines[:index.lineno - 1])) + index.col_offset
    need((start, start + len(index.id)) == span and text[span[0]:span[1]] == index.id, "span_is_not_the_index")
    names = [n for n in ast.walk(tree) if isinstance(n, ast.Name)]
    bound = {n.id for n in names if not isinstance(n.ctx, ast.Load)} | {x.arg for x in a.args} | {fn.name}
    need(not bound & {"enumerate", "set"}, "shadowed_builtin")
    need(sum(n.id == index.id for n in names) == 1 and index.id != a.args[0].arg and index.id != fn.name, "index_is_used_or_rebound")
    need(not any(isinstance(n, ast.Attribute) and (n.attr.startswith("__") or n.attr not in ("add", "append")) for n in ast.walk(tree)), "attribute_access")
    for c in (n for n in ast.walk(tree) if isinstance(n, ast.Call)):
        ok = not c.keywords and ((isinstance(c.func, ast.Name) and ((c.func.id == "set" and not c.args) or c is loop.iter))
              or (isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Name) and len(c.args) == 1))
        need(ok, "call_or_dynamic_access")
    need(not {n.id for n in names} & {"locals", "globals", "vars", "eval", "exec", "dir", "getattr", "setattr"}, "dynamic_access")
    return {"source_sha256": digest(text), "span": list(span), "diagnostic": entries[0], "index_occurrences": 1,
            "verifier": "parser syntax walk position-unused/1", "assumption": "reading a record field has no side effects"}

def apply_policy(region, result, proof):
    """Suppress only the proven diagnostic. A missing, foreign or stale proof changes nothing."""
    if proof is None or not result.usable: return result
    try: fresh = prove(region.text, result.reading)
    except Decline: return result
    if fresh != proof: return result
    left = tuple(u for u in result.reading.unresolved if u != proof["diagnostic"])
    return replace(result, reading=replace(result.reading, unresolved=left))
