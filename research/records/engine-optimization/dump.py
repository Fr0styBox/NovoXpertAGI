"""One arm, one piece, one thread count, one set of weights, in this process. Prints digests as one JSON line.

    python dump.py ARM PIECE THREADS [served|neighbour|study_config]
"""
import sys
import time

from common import A3, ARMS, Engine, arm_digest, digest, flat, frozen, problem_args, require_free_machine, sha
import json


def native_answer(engine, task):
    """The base model's own hard decision (the study's rule), from each core's own function."""
    if task != A3 or engine.arm == "research":
        return None
    if engine.arm == "study":
        from ergt_reviewer.native_solver import hard_solutions_from_outputs
        from study_side import names
        back = {new: old for old, new in names().items()}
        outputs, config = {back.get(k, k): v for k, v in engine.last.items()}, engine.reader(task).model.inner.config
    else:
        from ergt.core.native_solver import hard_solutions_from_outputs
        outputs, config = engine.last, engine.reader(task).model.config
    with engine.torch.inference_mode():
        solved, _ = hard_solutions_from_outputs(outputs, config)
    return {k: digest(v) for k, v in vars(solved).items()}


def main():
    arm, piece, threads = sys.argv[1], sys.argv[2], int(sys.argv[3])
    weights = sys.argv[4] if len(sys.argv) > 4 else "served"
    only = set(sys.argv[5].split(",")) if len(sys.argv) > 5 else None       # problem ids, for the smoke test
    require_free_machine()
    problems = [p for p in frozen("panel.json")["problems"] if p["piece"] == piece and (only is None or p["id"] in only)]
    if not problems:
        sys.exit(f"no problems in {piece}")
    began, engine, rows = time.perf_counter(), Engine(arm, threads, weights), {}
    for problem in problems:
        row = rows[problem["id"]] = {}
        try:
            record, extra = engine.read(problem["task"], problem_args(problem))
        except Exception as error:
            if piece != "refusals":
                raise
            row["refused"] = [type(error).__name__, str(error)]
            continue
        if engine.forwards != 1:
            raise SystemExit(f"{problem['id']}: {engine.forwards} forward passes")
        row.update(outputs={k: digest(v) for k, v in flat(engine.last).items()}, record=sha(json.dumps(record)),
                   decision=record["decision"], native=native_answer(engine, problem["task"]), **extra)
    print(json.dumps({"arm": arm, "piece": piece, "threads": engine.torch.get_num_threads(), "weights": weights,
                      "torch": engine.torch.__version__, "source": arm_digest(arm), "complete": only is None,
                      "seconds": round(time.perf_counter() - began, 1), "rows": rows}))


if __name__ == "__main__":
    main()
