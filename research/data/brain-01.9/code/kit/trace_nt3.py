"""Trace addon for the frozen NT3 typed shortest-derivation reader. Stdlib only.

Edges are (source, target, term). The caller provides the actual composition
and solver, the predicted graph, and the public query. No labels enter tracing.
Costs are positive integers. The support DAG represents all shortest proofs.
"""
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from ask_policy import plan as parent_plan


@dataclass
class Trace:
    outcome: dict
    costs: dict
    parents: dict
    roots: tuple
    contenders: tuple
    may: frozenset
    must: frozenset
    gap: dict

    def leaves(self, node):
        """Expand all shortest derivations without enumerating all full trees."""
        @lru_cache(None)
        def visit(n):
            if self.costs[n] == 1:
                return frozenset([n])
            return frozenset().union(*(visit(i) | visit(j) for i,j in self.parents[n]))
        return visit(node)


def checked_graph(raw):
    edges = frozenset(raw)
    if any(a==b for a,b,_ in edges) or len({(a,b) for a,b,_ in edges})!=len(edges):
        raise ValueError("Expected one emitted label per distinct ordered pair")
    return edges


def _joins(cost, compose):
    out = defaultdict(list)
    for e in cost:
        out[e[0]].append(e)
    for left,x in cost.items():
        a,b,r = left
        for right in out[b]:
            _,c,s = right
            if a == c:
                continue
            word = compose(r,s)
            if word is not None:
                yield (a,c,word), left, right, x + cost[right]


def trace(raw, query, compose, solve, *, cap=64):
    """Build an independent synchronous closure and check the actual solver."""
    edges = checked_graph(raw)
    start, end = query
    if start == end:
        raise ValueError("Distinct endpoints required")
    cost = {e:1 for e in edges}
    for _ in range(cap):
        new = cost.copy()
        for node, left, right, value in _joins(cost,compose):
            if value < new.get(node, float("inf")):
                new[node] = value
        if new == cost:
            break
        cost = new
    else:
        raise ValueError("No convergence certificate. Keep this trace incomplete.")
    parents = defaultdict(set)
    for node, left, right, value in _joins(cost,compose):
        if value == cost[node]:
            parents[node].add((left,right))
    if any(w>1 and not parents[e] for e,w in cost.items()):
        raise ValueError("Unwitnessed derived label")
    contenders = tuple(sorted((e for e in cost if e[:2] == (start,end)),
                              key=lambda e:(cost[e],e[2])))
    best = cost[contenders[0]] if contenders else None
    roots = tuple(e for e in contenders if cost[e]==best)
    ans = roots[0][2] if len(roots)==1 else None
    status = "no_path" if not roots else ("tie" if len(roots)>1 else "answered")
    outcome = dict(answer=ans,status=status,cost=best)
    actual = solve(edges)
    if any(actual[k]!=v for k,v in outcome.items()):
        raise ValueError("Trace/solver mismatch. Never score a mismatched decision.")

    @lru_cache(None)
    def support(node):
        if cost[node]==1:
            return frozenset([node]),frozenset([node])
        combos = [(support(l)[0]|support(r)[0],support(l)[1]|support(r)[1])
                  for l,r in parents[node]]
        return (frozenset().union(*(p for p,q in combos)),
                frozenset.intersection(*(q for p,q in combos)))

    may = frozenset().union(*(support(n)[0] for n in roots))
    must = frozenset.intersection(*(support(n)[1] for n in roots)) if roots else frozenset()
    gap = {}
    if not roots:
        left = [e for e in cost if e[0]==start]
        right = [e for e in cost if e[1]==end]
        joins = [(i,j) for i in left for j in right if i[1]==j[0] and compose(i[2],j[2]) is None]
        gap = dict(from_head=left, to_tail=right, blocked_joins=joins)
    return Trace(outcome,cost,dict(parents),roots,contenders,may,must,gap)


def exact_group(edge, inverse):
    """Reversible equivalents only. None signals an unavailable inverse."""
    rev = inverse(edge)
    if (rev is None or rev[:2] != (edge[1],edge[0]) or inverse(rev)!=edge):
        return frozenset([edge])
    return frozenset([edge,rev])


def groups(raw, inverse):
    return {exact_group(e,inverse) for e in checked_graph(raw)}


def intervene(raw, group, yes):
    """Only in a disposable view. YES closes a unique exact inverse and
    replaces conflicting labels at its ordered slots under NT3's contract.
    NO removes only that proposition and its identical inverse if emitted.
    """
    edges = checked_graph(raw)
    if type(yes) is not bool or not group or not edges.intersection(group):
        raise ValueError("Expected a proposed reading and a binary reply")
    if not yes:
        return edges.difference(group)
    targets = {e[:2] for e in group}
    return checked_graph([e for e in edges if e[:2] not in targets] + list(group))


def probes(raw, result, inverse, solve):
    """One step with no checker replies. Both branches always start from C."""
    edges = checked_graph(raw)
    records = {}
    for g in groups(edges,inverse):
        answers = {}
        for yes in (False,True):
            candidate = intervene(edges,g,yes)
            answers[yes] = result.outcome if candidate==edges else solve(candidate)
        no,yes = answers[False],answers[True]
        # A change from tie to no_path is diagnostic, not an answer change.
        records[g] = dict(no=no,yes=yes,on_min=bool(g & result.may),
                          hits_must_leaf=bool(g & result.must),
                          pivotal=yes["answer"]!=no["answer"],
                          status_split=yes["status"]!=no["status"],
                          no_changes_answer=no["answer"]!=result.outcome["answer"],
                          yes_changes_answer=yes["answer"]!=result.outcome["answer"])
    return records


def tier(result, group, record):
    """Rank an alternative answer above a traceable escape from abstention.

    This is an exploratory priority, never an instruction to delete or repair.
    """
    if not group & result.costs.keys():
        raise ValueError("unknown group")
    current = result.outcome["answer"]
    no, yes = record["no"]["answer"], record["yes"]["answer"]
    if no != current and not record["on_min"]:
        raise ValueError("removal without a witness. Check graph parity.")
    if current is not None and no is not None and no != current and group & result.may:
        return 2
    if current is None and (yes is not None or no is not None):
        return 1
    return 0


def plan_trace(pool, tiers, limit, *, salt="brain-01.2-fixed"):
    """Preserve H order inside each tier, including its opaque tie rule."""
    pool = list(pool)
    if set(tiers)!={c.uid for c in pool} or any(type(x) is not int or x not in (0,1,2)
                                                for x in tiers.values()):
        raise ValueError("Need one blind trace tier for every candidate")
    parent_plan(pool,"H",limit,salt=salt)
    ordered = parent_plan(pool,"H",len(pool),salt=salt)
    return tuple(sorted(ordered,key=lambda uid:-tiers[uid])[:limit])
