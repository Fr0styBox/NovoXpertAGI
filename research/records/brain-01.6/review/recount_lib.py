"""Own solver, gate, probes and scoring for the 01.6 recount. Only the vocabulary, rule table and slot classes are imported."""
import sys, json, hashlib, time
from itertools import product
from collections import defaultdict, Counter
sys.dont_write_bytecode = True
sys.path[:0] = ["<WORK>/brain016/run"]
from common16 import K, SLOTS, partial, table_of
R = "<WORK>/brain016/"; SEED = 74300016
rd = lambda p: json.load(open(p, encoding="utf-8"))
LEX, INV = K.LEXICON, K.INVERSE_TYPE
WORD = {v: k for k, v in LEX.items()}
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
def tie(*x): return sha(json.dumps([SEED, *x], sort_keys=True, separators=(",", ":")))

def closure(edges, table):
    """cost[(a,b,word)] by increasing cost (Dijkstra-like levels); every step costs one link. No loops a->a."""
    cost = {}; level = {1: set()}
    for a, b, w in edges:
        if a != b: cost[a, b, w] = 1; level[1].add((a, b, w))
    out, inn = defaultdict(set), defaultdict(set)
    c = 1; todo = {1: set(level[1])}
    while todo:
        c = min(todo); batch = [n for n in todo.pop(c) if cost[n] == c]
        for n in batch: out[n[0]].add(n); inn[n[1]].add(n)
        for a, b, w in batch:
            for x, y, v in list(out[b]):
                if y != a: relax(cost, todo, a, y, w, v, c + cost[x, y, v], table)
            for x, y, v in list(inn[a]):
                if x != b: relax(cost, todo, x, b, v, w, c + cost[x, y, v], table)
    return cost
def relax(cost, todo, s, t, w, v, c, table):
    r = table.get((LEX[w][0], LEX[v][0]))
    if r is None: return
    n = (s, t, WORD[r, LEX[v][1]])
    if c < cost.get(n, 10**9): cost[n] = c; todo.setdefault(c, set()).add(n)
def answer(cost, q):
    f = {n[2]: c for n, c in cost.items() if n[:2] == tuple(q)}
    if not f: return None, None
    m = min(f.values()); best = [w for w, c in f.items() if c == m]
    return (best[0] if len(best) == 1 else None), m
_memo = {}
def solve(edges, q, table):
    key = (frozenset(edges), frozenset(table.items()))
    if key not in _memo: _memo[key] = closure(edges, table)
    return answer(_memo[key], q)
def cost_of(edges, table):
    solve(edges, (0, 1), table); return _memo[frozenset(edges), frozenset(table.items())]
def parents(cost, n, table):
    a, b, w = n; out = []
    for (x, y, v), c in cost.items():
        if x == a and y != b and c < cost[n]:
            for (p, z, u), d in cost.items():
                if p == y and z == b and c + d == cost[n]:
                    r = table.get((LEX[v][0], LEX[u][0]))
                    if r and WORD[r, LEX[u][1]] == w: out.append(((x, y, v), (p, z, u)))
    return out
def slots_used(edges, q, table, pair):
    """Uncertain slots in any cheapest proof of the unique answer."""
    a, _ = solve(edges, q, table)
    if a is None: return None, frozenset()
    where = {k: j for j, s in enumerate(pair) for k in SLOTS[s]}
    cost = cost_of(edges, table); seen, stack, use = set(), [(q[0], q[1], a)], set()
    while stack:
        n = stack.pop()
        if n in seen: continue
        seen.add(n)
        if cost[n] == 1: continue
        for l, r in parents(cost, n, table):
            j = where.get((LEX[l[2]][0], LEX[r[2]][0]))
            if j is not None: use.add(j)
            stack += [l, r]
    return a, frozenset(use)
def flip(e, sex): return e[1], e[0], WORD[INV[LEX[e[2]][0]], sex[e[0]]]
def mustmay(edges, q, table, canon):
    a, _ = solve(edges, q, table)
    if a is None: return frozenset(), frozenset()
    cost, memo = cost_of(edges, table), {}
    def go(n):
        if n not in memo:
            if cost[n] == 1: memo[n] = (frozenset([canon(n)]),) * 2
            else:
                z = [(go(l), go(r)) for l, r in parents(cost, n, table)]
                memo[n] = frozenset.intersection(*[l[0] | r[0] for l, r in z]), frozenset.union(*[l[1] | r[1] for l, r in z])
        return memo[n]
    return go((q[0], q[1], a))
def gate(receipts, fc, worlds, roots):
    """fc[u] = [(answer, slots)] per world. Two different roots must each pin the slot in every surviving world."""
    alive = [i for i in range(len(worlds)) if all(fc[u][i][0] in (None, y) for u, y in receipts)]
    rules = {}
    for j in range(len(worlds[0])):
        v = {worlds[i][j] for i in alive}
        if len(v) != 1: continue
        ok = set()
        for u, y in receipts:
            if all(fc[u][i][0] == y and j in fc[u][i][1] and any(fc[u][k][0] not in (None, y) for k in range(len(worlds)) if worlds[k][j] != worlds[i][j] and all(worlds[k][m] == worlds[i][m] for m in range(len(worlds[0])) if m != j)) for i in alive): ok.add(roots[u])
        if len(ok) >= 2: rules[j] = v.pop()
    return alive, rules
def probe_list(rules, bank, fa, worlds, roots, spent):
    ins = [i for i, w in enumerate(worlds) if all(w[j] == v for j, v in rules.items())]; out = [i for i in range(len(worlds)) if i not in ins]
    rows = []
    for u in bank:
        if roots[u] in spent: continue
        want = {fa[u][i] for i in ins}
        if len(want) != 1 or None in want: continue
        w, = want; sep = sum(fa[u][i] is not None and fa[u][i] != w for i in out)
        if sep: rows.append((u, w, sep, len(out)))
    return sorted(rows, key=lambda r: (-r[2], sha("B016-v1|" + r[0]), r[0]))
def grade(rules, truth):
    if not rules: return "no admission"
    bad = sum(truth[j] != v for j, v in rules.items())
    return "right" if not bad else "wrong" if bad == len(rules) else "mixed"
val = lambda a, r: 0 if a is None else 1 if a == r else -1
def g3(a, r): return "open" if a is None else "right" if a == r else "wrong"
def move(b, a, r): return ("unsupported accept" if a is not None else "unsupported open") if r is None else g3(b, r) + ">" + g3(a, r)
class D: pass
def data():
    d = D()
    d.items = {i["id"]: i for i in rd(R + "run/items.json")}
    d.read = {}
    for l in open(R + "run/panel.jsonl", encoding="utf-8"):
        r = json.loads(l); d.read[r["id"]] = [tuple(e) for e in r["edges"]]
    d.plans = rd(R + "run/plans.json")["plans"]; d.roots = rd(R + "run/registry.json"); d.L = rd(R + "run/locked.json")
    g = rd(R + "sealed/gold.json"); d.gold = g["stories"]; d.truth = {e["episode"]: e["truth"] for e in g["episodes"]}; d.goldeps = g["episodes"]
    d.check = rd(R + "sealed/checker.json"); d.eps = {e["episode"]: e for e in rd(R + "run/episodes.json")}
    d.worlds = {n: list(product(*e["domains"])) for n, e in d.eps.items()}
    d.sib = defaultdict(list)
    for x in rd(R + "run/siblings.json"): d.sib[x["episode"]].append(x["id"])
    d.twin = {n: next(m for m in d.eps if m != n and d.eps[m]["twin"] == e["twin"]) for n, e in d.eps.items()}
    return d
def view(items, read, u):
    p = items[u]["people"]; return read[u], tuple(p.index(x) for x in items[u]["question"]), [items[u]["genders"][x] for x in p]
def tab(d, n, rules): return table_of(d.eps[n]["pair"], {int(j): v for j, v in rules.items()})
def level(d, rows):
    """(episode, snapshot, value) -> snapshots within episode -> episodes within twin pair"""
    s = defaultdict(list); [s[n, k].append(v) for n, k, v in rows]
    e = defaultdict(list); [e[n].append(sum(v) / len(v)) for (n, _), v in s.items()]
    t = defaultdict(list); [t[d.eps[n]["twin"]].append(sum(v) / len(v)) for n, v in e.items()]
    return {str(k): round(sum(v) / len(v), 4) for k, v in sorted(t.items())}
class Count:
    def __init__(s): s.n, s.bad, s.ex = Counter(), Counter(), defaultdict(list)
    def __call__(s, part, mine, theirs, tag=""):
        s.n[part] += 1
        if mine != theirs: s.bad[part] += 1; s.ex[part].append(str((tag, mine, theirs))[:200]) if len(s.ex[part]) < 3 else None
    def out(s): return {p: dict(compared=s.n[p], mismatches=s.bad[p]) for p in s.n}
