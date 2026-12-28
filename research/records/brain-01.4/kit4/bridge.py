"""Brain 01.4. Offline policy reference, no label store, teacher, or ERGT imports.

worlds: Cartesian product of candidate values for opaque uncertain rule slots.
A forecast is the predicted ordinary donor answer and union of uncertain slots
found by backtracking its cheapest proofs. None means unknown, never a negative.
A ledger and the native solver are supplied by the private local adapter.
"""
from dataclasses import dataclass
from itertools import product
from collections import Counter
from hashlib import sha256
from math import isfinite


def text_id(x):
    return isinstance(x, str) and bool(x.strip())


@dataclass(frozen=True)
class Forecast:
    answer: str | None
    slots: frozenset[int]


@dataclass(frozen=True)
class Donor:
    uid: str
    root: str
    predictions: tuple[Forecast, ...]
    risk: float = 0.0     # optional diagnostic only, no truth from the scored panel


def from_trace(trace, slot_of_join):
    """Convert a real 01.2T trace into a prediction. Use a fresh trace per world.

    slot_of_join(left_word, right_word) maps only to the uncertain slot index or
    None. It must not look up the true composition result. A tie carries no vote.
    """
    ans = trace.outcome['answer']
    if ans is None:
        return Forecast(None, frozenset())
    if len(trace.roots) != 1 or trace.roots[0][2] != ans:
        raise ValueError('answer/root mismatch')
    stack, seen, slots = list(trace.roots), set(), set()
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        if trace.costs[node] == 1:
            continue
        parents = trace.parents[node]
        if not parents:
            raise ValueError('unwitnessed composed term')
        for left, right in parents:
            if (trace.costs[left] + trace.costs[right] != trace.costs[node] or
                    left[1] != right[0] or (left[0], right[1]) != node[:2]):
                raise ValueError('invalid proof join')
            slot = slot_of_join(left[2], right[2])
            if slot is not None:
                slots.add(slot)
            stack.extend((left, right))
    return Forecast(ans, frozenset(slots))


def bucket_risk(errors, total):
    """Smoothed prior error frequency from *independently checked* old cases."""
    if type(errors) is not int or type(total) is not int or not 0 <= errors <= total:
        raise ValueError('expected 0 <= errors <= total')
    return (errors + 1) / (total + 2)


class Bridge:
    def __init__(self, domains, donors):
        domains = tuple(tuple(d) for d in domains)
        if not 1 <= len(domains) <= 2 or any(
                not 2 <= len(d) <= 4 or not all(map(text_id,d)) or len(set(d)) != len(d)
                for d in domains):
            raise ValueError('expected 1-2 nontrivial slots of 2-4 candidate types')
        self.worlds = tuple(product(*domains))
        self.slots = range(len(domains))
        rows = tuple(donors)
        self.d = {r.uid:r for r in rows}
        if not rows or len(rows) != len(self.d):
            raise ValueError('empty or duplicate donor IDs')
        for r in rows:
            if not text_id(r.uid) or not text_id(r.root) or not isfinite(r.risk) or not 0 <= r.risk <= 1:
                raise ValueError('bad donor')
            if len(r.predictions) != len(self.worlds):
                raise ValueError('one forecast per world required')
            for p in r.predictions:
                if (p.answer is not None and not text_id(p.answer)) or not set(p.slots) <= set(self.slots):
                    raise ValueError('invalid forecast')
        self.neighbours = {(i,j): tuple(k for k,w in enumerate(self.worlds)
                                       if w[j]!=v[j] and w[:j]+w[j+1:]==v[:j]+v[j+1:])
                           for i,v in enumerate(self.worlds) for j in self.slots}

    def _supports(self, row, reply, i, j):
        """A changed slot alone must change a known prediction in this story."""
        fact = row.predictions[i]
        return (fact.answer == reply and j in fact.slots and
                any(row.predictions[k].answer not in (None, reply)
                    for k in self.neighbours[i,j]))

    def state(self, observations=(), *, use_trace=True):
        """Recompute from active independent receipts. No persistent mutation."""
        observations = tuple(observations)
        roots = set()
        for uid, reply in observations:
            row = self.d[uid]
            if not text_id(reply) or row.root in roots:
                raise ValueError('empty answer or repeated lineage')
            roots.add(row.root)
        alive = tuple(i for i in range(len(self.worlds))
                      if all(self.d[u].predictions[i].answer in (None,y) for u,y in observations))
        result = dict(alive=alive, conflict=not alive, unique={}, support={}, rules={})
        if not alive:
            return result
        for j in self.slots:
            values = {self.worlds[i][j] for i in alive}
            if len(values) != 1:
                continue
            result['unique'][j] = next(iter(values))
            witnesses = tuple(sorted(self.d[u].root for u,y in observations if
                              all((self._supports(self.d[u], y, i, j) if use_trace else
                                   (self.d[u].predictions[i].answer == y and
                                    any(self.d[u].predictions[k].answer not in (None,y)
                                        for k in self.neighbours[i,j]))) for i in alive)))
            result['support'][j] = witnesses
            if len(witnesses) >= 2:
                result['rules'][j] = result['unique'][j]
        return result

    @staticmethod
    def sandbox_only(state):
        """One-root preview. Never pass this mapping to the persistent writer."""
        return {j:val for j,val in state['unique'].items() if state['support'][j]}

    def rank(self, observations, menu, policy='trace', salt='brain-014-v1'):
        """No oracle, target input, hidden rule, or target-derived count enters here.

        Returns (opaque ID or None for STOP, all score records). The reference
        score measures projected independent support, not ground-truth utility.
        """
        obs, menu = tuple(observations), tuple(menu)
        names = ('trace','admission','split','path','risk_trace','forecast')
        if policy not in names or len(set(menu)) != len(menu):
            raise ValueError('invalid policy or menu')
        previous = {self.d[u].root for u,_ in obs}
        fresh = {self.d[u].root for u in menu}
        if previous & fresh or len(fresh)!=len(menu):
            raise ValueError('use disjoint canonical donor families')
        before = self.state(obs)
        alive = before['alive']
        if not alive or len(before['rules']) == len(self.slots) or not menu:
            return None, {}
        n = len(alive)
        plain_prior = self.state(obs, use_trace=False)
        def projected(state):
            return state['rules'] if obs else self.sandbox_only(state)
        def active(u,j):
            return any(j in self.d[u].predictions[i].slots and
                       self.d[u].predictions[i].answer is not None for i in alive)
        paths = {u:{j for j in self.slots if j not in before['rules'] and active(u,j)}
                 for u in menu}
        scores = {}
        for u in menu:
            r = self.d[u]
            counts = Counter(r.predictions[i].answer for i in alive)
            counts.pop(None, None)
            known = sum(counts.values())
            split = sum(a*(known-a) for a in counts.values())/(n*(n-1)) if n>1 else 0.
            mass = trace = plain = 0.
            branches = {}
            for reply,count in sorted(counts.items()):
                after = self.state(obs+((u,reply),))
                plain_after = self.state(obs+((u,reply),), use_trace=False)
                plain += count/n * len(set(projected(plain_after))-set(projected(plain_prior)))
                additions = set(projected(after))-set(projected(before))
                branches[reply] = sorted(additions)
                for j in sorted(additions):
                    coverage = sum(j in paths[v] for v in menu if v!=u)
                    mass += count/n
                    trace += count/n * (1 + coverage / max(1,len(menu)-1))
            scores[u] = dict(trace=trace, admission=mass, forecast=plain, split=split,
                             path=len(paths[u]), risk_trace=(1-r.risk)*trace,
                             possible=branches)
        # Cold planning uses a quarantined one-root preview, never durable authority.
        # If the admission score is zero for everyone, use split and label fallback.
        use = policy
        if policy in ('trace','admission','risk_trace','forecast') and not any(
                s[policy]>0 for s in scores.values()):
            use = 'split'
        def tie(u):
            return sha256((salt+'|'+u).encode()).hexdigest()
        for s in scores.values():
            s.update(effective=use, score=s[use])
        best = min(menu, key=lambda u:(-scores[u]['score'],tie(u),u))
        return (best if scores[best]['score'] > 0 else None), scores


def transitions(gold, before, after):
    """Score only after locking. Gold None denotes unsupported challenge cases."""
    if not (gold.keys()==before.keys()==after.keys()):
        raise ValueError('mismatched stable IDs')
    def status(g,p):
        if p is None:
            return 'open'
        return 'correct' if p==g else 'wrong'
    table = {a+'->'+b:0 for a in ('correct','wrong','open') for b in ('correct','wrong','open')}
    challenge = Counter()
    for uid,g in gold.items():
        x,y = before[uid],after[uid]
        if g is None:
            challenge['total'] += 1
            challenge['accepted_before'] += int(x is not None)
            challenge['accepted_after'] += int(y is not None)
            challenge['new_accepts'] += int(x is None and y is not None)
        else:
            table[status(g,x)+'->'+status(g,y)] += 1
    gains = table['open->correct'] + table['wrong->correct']
    losses = table['correct->open'] + table['correct->wrong']
    return dict(supported=table, gains=gains, losses=losses, net=gains-losses,
                new_wrong=table['open->wrong']+table['correct->wrong'],
                unsupported=dict(challenge))
