"""Run a synthetic read and replay checks only. No real model, data or training."""
import json
from dataclasses import replace
import run_checks  # sets up local reference and tests
from test_guarded import A, B, C, CHECKS, K, SITE, Tiny, snapshot, vote
from guarded_geometry import FrozenRead, guarded
from geometry_contract import shift


def result():
    view = snapshot()
    ok = vote(view)
    read = FrozenRead(Tiny((1, 1, 3, 3)), Tiny((1, 3)), [SITE],
                      scope=K.scope, active_worlds={0})
    def get(v, t):
        return read.apply(v, t, mode="E")[0][SITE.cell()]
    first = get(view, ok)
    drift = max(abs(get(view, ok) - first) for _ in range(1000))
    copied = snapshot([A, *[replace(A, event=f"copy-{i}") for i in range(100)]])
    recycled = snapshot([A, replace(B, prior_derived=True)])
    opposed = snapshot([A, replace(B, raw=.1)])
    deleted = snapshot([A,B,A], revoked={"r1"})
    alt = snapshot([A,B,C], revoked={"r1"})
    fault = vote(view, (*CHECKS[:2], replace(CHECKS[2], changed_cell=True, probe="bad")))
    bad = .4  # deliberately break rule 2 outside FrozenRead, to validate the drift test
    for _ in range(4):
        bad = guarded(bad, K, view, ok).after
    d = shift(.4, [(A.root,A.raw),(B.root,B.raw)])
    if not (.4 < first < d and drift == 0 and bad > first and fault.u == 0
            and copied.q == 0 and recycled.q == 0 and get(opposed, vote(opposed)) == .4
            and get(deleted,ok) == .4 and get(alt,ok) == .4 and get(view,fault) == .4):
        raise RuntimeError("synthetic control failed")
    return dict(evidence_kind="synthetic_contract_only", model_runs=0,
                real_accuracy_delta_pp=None, real_protection_rate=None,
                baseline=.4, old_D=d, guarded_E=first, epsilon=.20, R=1,
                Q=view.q, U=ok.u, replays=1000, max_abs_drift_from_first=drift,
                deliberate_raw_replacement_misuse_after_four=bad,
                single_root_plus_100_copies=copied.status,
                prior_derived_second_support=recycled.status,
                opposite_evidence_weight=get(opposed,vote(opposed)),
                after_withdrawal_and_replay=get(deleted,ok),
                independently_supported_remaining_roots=len(alt.entries),
                stale_ticket_after_change=get(alt,ok),
                synthetic_new_false_acceptance=fault.status,
                weight_after_quarantine=get(view,fault))


if __name__ == "__main__":
    print(json.dumps(result(), indent=2, allow_nan=False))
