"""Score a complete frozen C/D/E panel. Emit counts and percentages only."""

import argparse
from collections import Counter
import json
from pathlib import Path


ARMS = ("C", "D", "E")
FIELDS = {"case", "gold", *ARMS}
WRONG = {"supported_wrong", "unsupported_accepted"}


def _status(gold, answer):
    if gold is None:
        return "unsupported_abstained" if answer is None else "unsupported_accepted"
    if answer is None:
        return "supported_abstained"
    return "supported_correct" if answer == gold else "supported_wrong"


def _pct(n, d):
    return 100.0 * n / d if d else None


def _arm(states, n, u):
    c = Counter(states)
    s = n - u
    right, missed = c["supported_correct"], c["supported_abstained"]
    safe, false = c["unsupported_abstained"], c["unsupported_accepted"]
    accepted = n - missed - safe
    return dict(
        supported_correct=right, supported_wrong=c["supported_wrong"],
        supported_abstained=missed, unsupported_abstained=safe, unsupported_accepted=false,
        accepted=accepted, wrong_accepts=c["supported_wrong"] + false,
        supported_accuracy_pct=_pct(right, s), supported_coverage_pct=_pct(s - missed, s),
        unsupported_false_acceptance_pct=_pct(false, u), coverage_pct=_pct(accepted, n),
        accepted_accuracy_pct=_pct(right, accepted), decision_accuracy_pct=_pct(right + safe, n),
    )


def _paired(rows, states, arms, candidate, baseline):
    counts = Counter()
    changed_wrong = 0
    for row, before, after in zip(rows, states[baseline], states[candidate]):
        counts[before, after] += 1
        if before in WRONG and after in WRONG and row[baseline] != row[candidate]:
            changed_wrong += 1

    def count(condition):
        return sum(v for (a, b), v in counts.items() if condition(a, b))

    new, old = arms[candidate], arms[baseline]
    deltas = {key[:-4]: new[key] - old[key] if None not in (new[key], old[key]) else None
              for key in old if key.endswith("_pct")}
    return dict(
        gains=count(lambda a, b: a != b and b == "supported_correct"),
        losses=count(lambda a, b: a != b and a == "supported_correct"),
        new_wrong_accepts=count(lambda a, b: a not in WRONG and b in WRONG),
        new_wrong_after_abstention=count(lambda a, b: a.endswith("_abstained") and b in WRONG),
        wrong_accepts_removed=count(lambda a, b: a in WRONG and b not in WRONG),
        changed_wrong_to_wrong=changed_wrong,
        transitions={f"{a}->{b}": v for (a, b), v in sorted(counts.items())},
        delta_pp=deltas,
    )


def score(rows):
    """Require exact normalized labels. None means unsupported gold or abstention.

    Never encode a missing run, a timeout or a failed read as an abstention.
    Gaps in the assigned case list must be checked against the frozen manifest.
    """
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a nonempty list of paired cases")
    seen = set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError(f"row {i} requires exactly case, gold, C, D and E")
        for k, v in row.items():
            if k != "case" and v is None:
                continue
            if not isinstance(v, str) or not v.strip() or v.strip() != v:
                raise ValueError(f"invalid {k} in row {i}")
        if row["case"] in seen:
            raise ValueError(f"duplicate case in row {i}")
        seen.add(row["case"])
    n = len(rows)
    u = sum(r["gold"] is None for r in rows)
    states = {a: [_status(r["gold"], r[a]) for r in rows] for a in ARMS}
    arms = {a: _arm(states[a], n, u) for a in ARMS}
    pairs = (("E", "C"), ("E", "D"), ("D", "C"))
    comparisons = {f"{a}_vs_{b}": _paired(rows, states, arms, a, b) for a, b in pairs}
    return dict(total=n, supported=n - u, unsupported=u, arms=arms, comparisons=comparisons)


def _strict_object(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        raise ValueError("duplicate JSON field")
    return obj


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        panel = json.loads(args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=_strict_object)
        print(json.dumps(score(panel), sort_keys=True, indent=2, allow_nan=False))
    except (OSError, ValueError) as e:
        parser.error(str(e))
