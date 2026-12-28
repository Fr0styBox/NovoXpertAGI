"""Own solver and helpers. Only the lexicon, inverse and type list come from the project's kinship module."""
import json, heapq, hashlib, importlib.util, sys, time
from collections import defaultdict, Counter
from itertools import product, combinations
sys.dont_write_bytecode = True
R, S = "<WORK>/brain015/run/", "<WORK>/brain015/sealed/"
def L(f):
    with open(f, encoding="utf-8") as h: return json.load(h)
def dg(v): return hashlib.sha256(json.dumps(v, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
sp = importlib.util.spec_from_file_location("kin", "<WORK>/h2/pkg/ergt_text/kinship.py"); kin = importlib.util.module_from_spec(sp); sp.loader.exec_module(kin)
LEX, INV = kin.LEXICON, kin.INVERSE_TYPE
W = {v: k for k, v in LEX.items()}
def rules():
    out = {}
    for a in L(R + "asks.json").values():
        for k, v in a["partial"].items():
            k = tuple(k.split("+")); assert out.setdefault(k, v) == v
    return out
RULES = rules()
def mate(k): return INV[k[1]], INV[k[0]]
SL = []
for k in sorted(RULES):
    if not any(k in s for s in SL): SL.append((k, mate(k)) if mate(k) != k and mate(k) in RULES else (k,))
WHERE = {k: i for i, s in enumerate(SL) for k in s}
def put(t, s, v):
    t = dict(t); t[SL[s][0]] = v
    if len(SL[s]) == 2: t[SL[s][1]] = INV[v]
    return t
def without(slots): return {k: v for k, v in RULES.items() if WHERE[k] not in slots}
def inv(e, sex): return e[1], e[0], W[INV[LEX[e[2]][0]], sex[e[0]]]
def canon(e, sex): return min(tuple(e), inv(e, sex))

def relax(edges, table):
    """Knuth's best-first closure: every typed link leaves the heap once, at its lowest cost."""
    done, by_src, by_dst, heap, best = {}, defaultdict(list), defaultdict(list), [], {}
    for e in set(map(tuple, edges)):
        if e[0] != e[1]: best[e] = 1; heap.append((1, e))
    heapq.heapify(heap)
    def offer(c, a, b, w1, w2):
        if a == b: return
        t = table.get((LEX[w1][0], LEX[w2][0]))
        if t is None: return
        n = (a, b, W[t, LEX[w2][1]])
        if c < best.get(n, 1 << 30): best[n] = c; heapq.heappush(heap, (c, n))
    while heap:
        c, e = heapq.heappop(heap)
        if e in done: continue
        done[e] = c; a, b, w = e
        by_src[a].append(e); by_dst[b].append(e)
        for f in by_src[b]: offer(c + done[f], a, f[1], w, f[2])
        for f in by_dst[a]: offer(c + done[f], f[0], b, f[2], w)
    return done, by_src
def verdict(done, q):
    c = [(v, k[2]) for k, v in done.items() if k[0] == q[0] and k[1] == q[1]]
    if not c: return None, "no_path", None
    m = min(c)[0]; w = [x for v, x in c if v == m]
    return (w[0], "answered", m) if len(w) == 1 else (None, "tie", m)
def ans(edges, q, table): return verdict(relax(edges, table)[0], q)
def proof(edges, q, table):
    """answer, status, cost, links on some / on every cheapest derivation, rule classes on some cheapest derivation."""
    done, src = relax(edges, table); a, st, cost = verdict(done, q)
    if a is None: return a, st, cost, frozenset(), frozenset(), frozenset()
    memo = {}
    def up(n):
        if n in memo: return memo[n]
        if done[n] == 1: r = (frozenset([n]), frozenset([n]), frozenset())
        else:
            may, must, sl = set(), None, set()
            for l in src[n[0]]:
                if l[1] == n[1]: continue
                for r2 in src[l[1]]:
                    if r2[1] != n[1] or done[l] + done[r2] != done[n]: continue
                    k = LEX[l[2]][0], LEX[r2[2]][0]
                    if k in table and W[table[k], LEX[r2[2]][1]] == n[2]:
                        x, y = up(l), up(r2)
                        may |= x[0] | y[0]; m = x[1] | y[1]; must = m if must is None else must & m; sl |= x[2] | y[2] | {WHERE[k]}
            r = frozenset(may), frozenset(must), frozenset(sl)
        memo[n] = r; return r
    return (a, st, cost, *up((q[0], q[1], a)))
class Tally:
    def __init__(self): self.n, self.bad = Counter(), defaultdict(list)
    def eq(self, name, x, y, tag=""):
        self.n[name] += 1
        if x != y: self.bad[name].append([tag, str(x)[:160], str(y)[:160]])
    def show(self):
        for k, n in self.n.items(): print(k, "compared", n, "mismatches", len(self.bad[k]), self.bad[k][:4])
