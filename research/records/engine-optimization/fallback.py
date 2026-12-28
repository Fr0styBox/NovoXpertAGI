"""Fallback with the served weights: a failure is put into the optimized path; the reference answer must come back.

    python fallback.py [THREADS]
"""
import dataclasses
import json
import logging
import sys
from unittest import mock

from common import A3, Engine, frozen, problem_args, require_free_machine

TARGET = "ergt.optimized.frontier.frontier_geodesic_closure"


def main():
    require_free_machine()
    logging.disable(logging.CRITICAL)
    engine = Engine("optimized", int(sys.argv[1]) if len(sys.argv) > 1 else 2)
    problems = {p["id"]: p for p in frozen("panel.json")["problems"]}
    args = problem_args(problems["corridor-4-action"])
    engine.reader(A3)
    from ergt.optimized.frontier import frontier_geodesic_closure as real

    def broken(**inputs):
        raise MemoryError("injected")

    def cost(change):
        def closure(**inputs):
            result = real(**inputs)
            return dataclasses.replace(result, hard_action=change(result.hard_action))
        return closure

    reference, _ = engine.read(A3, args, "REFERENCE")
    cases = {
        "no fault": ("OPTIMIZED", real, ("OPTIMIZED", "requested", False, None)),
        "exception": ("OPTIMIZED", broken, ("REFERENCE", "optimized_path_failed", True, "MemoryError")),
        "NaN cost": ("OPTIMIZED", cost(lambda c: c.clone().fill_(float("nan"))), ("REFERENCE", "optimized_path_failed", True, "NonFiniteResult")),
        "infinite cost": ("OPTIMIZED", cost(lambda c: c.clone().fill_(float("inf"))), ("REFERENCE", "optimized_path_failed", True, "NonFiniteResult")),
        "wrong cost, diagnostic": ("DIAGNOSTIC", cost(lambda c: c + 1), ("REFERENCE", "diagnostic_mismatch", True, "DiagnosticMismatch")),
    }
    failed, out = 0, {}
    for name, (profile, closure, want) in cases.items():
        with mock.patch(TARGET, closure):
            record, extra = engine.read(A3, args, profile)
        got = extra["profile"]
        good = (json.dumps(record) == json.dumps(reference) and got["closure_calls"] == 1
                and (got["used"], got["reason"], got["fallback"], got["error_type"]) == want)
        failed += not good
        out[name] = {"passed": good, "profile": got}
    print(json.dumps(out, indent=1))
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
