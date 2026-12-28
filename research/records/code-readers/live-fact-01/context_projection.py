"""Project rival keys to their missing contextual roles for the bounded experiment.

This pure helper has no authority to assert a product fact. The caller establishes
scope, role alignment, provenance, the real D3 rivals and admissibility. It must
supply only current, authorized evidence for one reading and preserve budget use.
"""
from dataclasses import dataclass
from induce import infer


@dataclass(frozen=True)
class Decision:
    status: str
    rival_count: int
    possible_missing: tuple[tuple[int, ...], ...] = ()
    question: int | None = None
    proposed_missing: int | None = None


def decide(n_roles, read_key, evidence, *, checks_spent, allowed_roles):
    """Answer only which single absent role to probe, never the complete key.

    Each observation is a verified pair test as in induce. The original failing
    execution counts as one check. A withdrawal does not refund a spent check.
    This is a recommendation to the private graph, never permission to run code.
    """
    rows = tuple(evidence)
    if type(checks_spent) is not int or not len(rows) <= checks_spent <= 3:
        raise ValueError("Count every check, including the initial failure")
    r = infer(n_roles, read_key, rows, allowed_queries=())
    if r.status not in ("candidate", "ambiguous"):
        return Decision(r.status, len(r.survivors))
    # Limit this experiment to one implementation key and loss of distinct rows.
    if len(read_key) != 1 or any(o.executed_both and not o.required_both for o in rows):
        return Decision("unsupported_direction", len(r.survivors))
    rivals = r.survivors
    choices = tuple(sorted({tuple(sorted(k - read_key)) for k in rivals}))
    if len(choices) == 1:
        if len(choices[0]) != 1:
            return Decision("unsupported_missing_count", len(rivals), choices)
        return Decision("candidate", len(rivals), choices, proposed_missing=choices[0][0])
    if checks_spent == 3:
        return Decision("budget_exhausted", len(rivals), choices)
    scores = []
    for role in allowed_roles:
        if type(role) is not int or not 0 <= role < n_roles:
            raise ValueError("Invalid role")
        if role in read_key:
            continue
        yes = sum(role in p for p in choices)
        if 0 < yes < len(choices):
            scores.append((max(yes, len(choices)-yes), role))
    if not scores:
        return Decision("abstain", len(rivals), choices)
    # The tie-break is deterministic. It is not a learned preference.
    return Decision("ask", len(rivals), choices, question=min(scores)[1])
