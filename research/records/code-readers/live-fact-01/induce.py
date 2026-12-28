"""Private D3 reference for two-record, deterministic keep-first filters.

The caller establishes the profile, role alignment, source scope, trusted evidence,
and current evidence versions. Only abstract role differences enter this module.
No reader, wire format, persistent store, authorization or verifier is included.
"""
from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class Observation:
    changed: frozenset[int]    # exactly the roles whose values differ in a pair
    executed_both: bool        # trusted isolated run kept both ordered records
    required_both: bool        # an independent requirement test says to keep both


@dataclass(frozen=True)
class Result:
    status: str
    survivors: tuple[frozenset[int], ...] = ()
    question: frozenset[int] | None = None
    intended_key: frozenset[int] | None = None
    # A diagnostic probe changes one abstract role while all others are constant.
    # Positive means a missing distinction. Negative means an extra distinction.
    missing: tuple[int, ...] = ()
    extra: tuple[int, ...] = ()


def all_sets(universe):
    order = sorted(universe)
    for size in range(1, len(order) + 1):
        for group in combinations(order, size):
            yield frozenset(group)


def different(key, changed):
    return not key.isdisjoint(changed)


def infer(n_roles, read_key, observations, allowed_queries=None):
    """Rebuild from the current trusted evidence for one source version.

    Role IDs are zero-based, local slots in a frozen public role vocabulary.
    'candidate' is a research result. Admission, independent checking and export
    remain the host's responsibility. Call again after any evidence withdrawal.
    """
    if type(n_roles) is not int or not 1 <= n_roles <= 6:
        raise ValueError("Use 1 to 6 distinct roles")
    universe = frozenset(range(n_roles))

    def check(group, allow_empty=False):
        if not isinstance(group, frozenset) or not (group or allow_empty):
            raise ValueError("A role set must be a valid frozenset")
        if any(type(i) is not int or i not in universe for i in group):
            raise ValueError("Unknown role")

    check(read_key)
    rows = tuple(observations)
    for o in rows:
        if not isinstance(o, Observation):
            raise ValueError("Supply typed observations")
        check(o.changed, allow_empty=True)
        if type(o.executed_both) is not bool or type(o.required_both) is not bool:
            raise ValueError("Both observations must be explicit booleans")
    if any(different(read_key, o.changed) != o.executed_both for o in rows):
        return Result("reader_execution_conflict")

    keys = tuple(k for k in all_sets(universe)
                 if all(different(k, o.changed) == o.required_both for o in rows))
    if not keys:
        return Result("inconsistent_or_out_of_family")
    if not any(o.executed_both != o.required_both for o in rows):
        return Result("no_verified_failure", keys)
    if len(keys) > 1:
        queries = all_sets(universe) if allowed_queries is None else allowed_queries
        options = []
        for q in queries:
            check(q)
            yes = sum(different(k, q) for k in keys)
            if 0 < yes < len(keys):
                # Minimize the largest remaining set, then prefer simpler probes.
                options.append((max(yes, len(keys)-yes), len(q), tuple(sorted(q))))
        q = frozenset(min(options)[2]) if options else None
        return Result("ambiguous", keys, question=q)

    intended = keys[0]
    return Result("candidate", keys, intended_key=intended,
                  missing=tuple(sorted(intended - read_key)),
                  extra=tuple(sorted(read_key - intended)))
