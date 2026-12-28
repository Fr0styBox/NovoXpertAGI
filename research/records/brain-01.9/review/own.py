"""Independent rules for the recount of Brain 01.9, written from PLAN-19.md and the kit protocol. No scoring or policy module of the run is imported.
Only the word list, the inverse map and the composition table come from the reader study (data, not logic)."""
import sys, json, heapq
sys.dont_write_bytecode = True
from hashlib import sha256
from collections import defaultdict
RUN, SEALED = "<local>", "<local>"
sys.path.insert(0, "<local>")
import common as _c                                                  # loads the vocabulary only
_K, _, TYPE_RULES, _, _ = _c.resources()
WORDS, INV, WORD_OF = dict(_K.LEXICON), dict(_K.INVERSE_TYPE), dict(_K.WORD_OF)


def load(p):
    with open(p, encoding="utf-8") as h:
        return json.load(h)


def lines(p):
    with open(p, encoding="utf-8") as h:
        for l in h:
            yield json.loads(l)


def dig(v):
    return sha256(json.dumps(v, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def hx(prefix, uid):
    return sha256((prefix + "|" + uid).encode()).hexdigest()


# rule classes: a key and its mirror image
SLOTS, _seen = [], set()
for k in sorted(TYPE_RULES):
    if k not in _seen:
        m = (INV[k[1]], INV[k[0]])
        SLOTS.append((k,) if m == k or m not in TYPE_RULES else (k, m))
        _seen |= {k, m}


def table(pair, values):
    """All known compositions, the hidden slots of the episode filled only by `values` {local slot: type}."""
    hidden = {k for s in pair for k in SLOTS[s]}
    t = {k: v for k, v in TYPE_RULES.items() if k not in hidden}
    for j, v in values.items():
        ks = SLOTS[pair[j]]
        t[ks[0]] = v
        if len(ks) == 2:
            t[ks[1]] = INV[v]
    return t


def closure(edges, tab):
    """Cheapest derivation cost of every (a, b, word), settled in order of cost."""
    done, outg, inc, heap = {}, defaultdict(list), defaultdict(list), [(1, a, b, w) for a, b, w in edges if a != b]
    heapq.heapify(heap)
    while heap:
        c, a, b, w = heapq.heappop(heap)
        if (a, b, w) in done:
            continue
        done[a, b, w] = c
        outg[a].append((b, w, c)); inc[b].append((a, w, c))
        tw, sw = WORDS[w]
        for x, v, d in outg[b]:
            if x != a:
                r = tab.get((tw, WORDS[v][0]))
                if r is not None and (a, x, WORD_OF[r, WORDS[v][1]]) not in done:
                    heapq.heappush(heap, (c + d, a, x, WORD_OF[r, WORDS[v][1]]))
        for x, v, d in inc[a]:
            if x != b:
                r = tab.get((WORDS[v][0], tw))
                if r is not None and (x, b, WORD_OF[r, sw]) not in done:
                    heapq.heappush(heap, (c + d, x, b, WORD_OF[r, sw]))
    return done


def pick(done, h, t):
    f = {w: c for (a, b, w), c in done.items() if a == h and b == t}
    if not f:
        return None
    m = min(f.values()); best = [w for w, c in f.items() if c == m]
    return best[0] if len(best) == 1 else None


def proof_slots(done, tab, pair, h, t):
    """(answer, local hidden slots used by any cheapest proof of it)."""
    ans = pick(done, h, t)
    if ans is None:
        return None, []
    where = {k: j for j, s in enumerate(pair) for k in SLOTS[s]}
    into = defaultdict(list)
    for (a, b, w), c in done.items():
        into[a].append((b, w, c))
    todo, seen, used = [(h, t, ans)], set(), set()
    while todo:
        n = todo.pop()
        if n in seen or done[n] == 1:
            continue
        seen.add(n); a, b, w = n
        for m, x, c in into[a]:
            if m == b:
                continue
            for y, (ty, sy) in WORDS.items():
                d = done.get((m, b, y))
                if d is not None and c + d == done[n]:
                    k = (WORDS[x][0], ty); r = tab.get(k)
                    if r is not None and WORD_OF[r, sy] == w:
                        if k in where: used.add(where[k])
                        todo += [(a, m, x), (m, b, y)]
    return ans, sorted(used)


def graph(rec, readout):
    if readout == "A": return [tuple(e) for e in rec["edges"]]
    if readout == "S": return [tuple(e) for e in rec["sharp"]]
    top = {}
    for v in rec["evidence"]:
        if "score" in v and "anchor" in v and "slot" in v:
            k = v["anchor"], v["slot"]; top[k] = max(top.get(k, v["score"]), v["score"])
    return [tuple(e) for e, v in zip(rec["edges"], rec["evidence"]) if not all(k in v for k in ("anchor", "slot", "score")) or v["score"] == top[v["anchor"], v["slot"]]]


class Q:
    """One question: name, family, forecast per world, hidden slots on its cheapest proofs per world."""
    def __init__(self, r):
        self.uid, self.fam, self.f, self.s = r[0], r[1], r[2], [set(x) for x in r[3]]


class World:
    """All rules that depend on the list of worlds of one episode."""
    def __init__(self, W):
        self.W, self.n, self.memo = [tuple(w) for w in W], len(W), {}
        self.near = {(i, j): [h for h, x in enumerate(self.W) if x[j] != w[j] and all(x[k] == w[k] for k in range(len(w)) if k != j)] for i, w in enumerate(self.W) for j in range(len(w))}

    def live(self, obs):
        return [i for i in range(self.n) if all(t is None or q.f[i] is None or q.f[i] == t for q, t in obs)]

    def support(self, obs):
        """live worlds, values forced by them, and per forced slot the families whose reply votes for it in every live world."""
        k = tuple((q.uid, t) for q, t in obs)
        if k not in self.memo:
            L, forced, fam = self.live(obs), {}, {}
            if L and any(t is not None for _, t in obs):
                for j in range(len(self.W[0])):
                    v = {self.W[i][j] for i in L}
                    if len(v) == 1:
                        forced[j] = v.pop()
                        fam[j] = {q.fam for q, t in obs if t is not None and all(q.f[i] == t and j in q.s[i] and any(q.f[h] not in (None, t) for h in self.near[i, j]) for i in L)}
            self.memo[k] = L, forced, fam
        return self.memo[k]

    def gate(self, obs):
        L, forced, fam = self.support(obs)
        return {j: v for j, v in forced.items() if len(fam[j]) >= 2}

    def holds(self, i, lesson):
        return all(self.W[i][j] == v for j, v in lesson.items())

    def lawful(self, lesson, menu, spent):
        """{question: (expected term, separated worlds, exposed lesson slots)}"""
        home, out = [i for i in range(self.n) if self.holds(i, lesson)], {}
        for q in menu:
            e = {q.f[i] for i in home}
            if q.fam in spent or len(e) != 1 or None in e:
                continue
            y = next(iter(e)); sep = {i for i in range(self.n) if q.f[i] not in (None, y)}
            if sep:
                out[q.uid] = y, sep, {j for j in lesson if any(h in sep for i in home for h in self.near[i, j])}
        return out


def key(r):
    return ",".join(f"{j}={v}" for j, v in sorted(r.items()))


def branch(q, t):
    return "?" if t is None else t if t in q.f else "*"


class History:
    def __init__(self, ep, sid, world, lesson, receipts, standard, expanded):
        self.ep, self.sid, self.w, self.lesson, self.rec = ep, sid, world, lesson, receipts
        self.std, self.exp = standard, expanded
        self.spent, self.by = {q.fam for q, _ in receipts}, {q.uid: q for q in expanded}

    # questions
    def first(self):
        r = self.w.lawful(self.lesson, self.exp, self.spent)
        if not r: return None, None
        u = min(r, key=lambda u: (-len(r[u][2]), -len(r[u][1]), hx("B016-v1", u), u))
        return self.by[u], r[u]

    def recover(self, q, t, menu):
        if t not in q.f: return None
        A, best = self.w.live([(q, t)]), None
        for p in menu:
            if p.fam in self.spent or p.fam == q.fam: continue
            n = sum(len(set(self.w.gate([(q, t), (p, p.f[i])])) & set(self.lesson)) for i in A if p.f[i] is not None)
            if n:
                k = (-n, hx("NX017-v1", p.uid), p.uid)
                if best is None or k < best[0]: best = k, p
        return best and best[1]

    def second(self, q, info, t, old=False):
        if t is not None and t != info[0]:
            return (self.recover(q, t, self.std) if old else None) or self.recover(q, t, self.exp)
        left = set(self.lesson) - (info[2] if t is not None else set())
        r = self.w.lawful(self.lesson, self.exp, self.spent | {q.fam})
        c = [(-len(x[2] & left), -len(x[1]), hx("B016-v1", u), u) for u, x in r.items() if x[2] & left]
        return self.by[min(c)[-1]] if c else None

    def third(self, obs):
        """(target, uniform, eligible, unused, reason for none)"""
        L, forced, fam = self.w.support(obs)
        if not L: return None, None, [], [], "conflict: no world left"
        if any(self.w.holds(i, self.lesson) for i in L): return None, None, [], [], "no dispute: the replies fit the whole lesson"
        kept = {j for j, v in self.lesson.items() if forced.get(j) == v}
        aim = {j for j in kept if len(fam[j]) < 2}
        if not aim: return None, None, [], [], "dispute, but no lesson value is forced by the replies" if not kept else "dispute, every surviving lesson value already has two families"
        gone, rows, unused = self.spent | {q.fam for q, _ in obs}, [], []
        for p in self.exp:
            if p.fam in gone: continue
            unused.append(p.uid)
            g = [0 if p.f[i] is None else len(aim & set(self.w.gate(obs + [(p, p.f[i])]))) for i in L]
            if sum(g): rows.append((-sum(g), -min(g), hx("follow19", p.uid), p.uid))
        if not rows: return None, None, [], unused, "dispute, target exists, no unused question can earn it" if unused else "dispute, target exists, no unspent family"
        E = [r[-1] for r in sorted(rows)]
        past = [[q.uid, branch(q, t)] for q, t in obs]
        return E[0], min(E, key=lambda u: dig(["brain-019", "uniform19", self.ep, self.sid, past, u])), E, unused, None

    # served rules
    def serve(self, obs):
        w, U = self.w, self.lesson
        A = w.live(obs)
        own = [i for i in w.live(self.rec) if i in A]
        out = {"N": {}, "U": U}
        if not A:
            out.update({"R-matched": {}, "W": {}, "D": {}}); return out, "conflict"
        if own or len(A) == w.n:
            out.update({"R-matched": U, "D": U})
            # W looks at the lesson, R at the receipts; with two admitted slots this is the same world
            out["W"] = U if any(w.holds(i, U) for i in A) else None
            return out, "kept"
        fresh = w.gate(obs)
        # receipts that the replies leave standing: every largest consistent part must still gate the value
        sets = [w.gate([r]) for r in self.rec if set(w.live([r])) & set(A)] or [{}]
        keep = {j: v for j, v in sets[0].items() if all(s.get(j) == v for s in sets)}
        R = {j: v for j, v in {**fresh, **keep}.items() if not (j in fresh and j in keep and fresh[j] != keep[j])}
        L, forced, _ = w.support(obs)
        if any(w.holds(i, U) for i in L): W = U
        else: W = {**{j: v for j, v in U.items() if forced.get(j) == v}, **{j: v for j, v in fresh.items() if j in U}}
        out.update({"R-matched": R, "W": W, "D": {}})
        return out, "disputed"

    def play(self, reply, old=False):
        """The dialogue for one deterministic checker. Returns served rules per arm and what was asked."""
        q, info = self.first(); obs = []; chosen = []
        if q:
            t = reply(q.uid); obs = [(q, t)]
            p = self.second(q, info, t, old)
            if p: obs.append((p, reply(p.uid)))
        got, status = self.serve(obs)
        target, uni, E, unused, why = self.third(obs) if obs else (None, None, [], [], "no lawful first question")
        after = lambda u: self.w.gate(obs + [(self.by[u], reply(u))])
        got["F3"] = after(target) if target else got["R-matched"]
        got["UNI"] = after(uni) if target else got["R-matched"]
        return got, dict(asked=[[x.uid, t] for x, t in obs], status=status, target=target, uniform=uni, eligible=E, unused=unused, why=why, after={u: key(after(u)) for u in E}, any={u: key(after(u)) for u in unused})
