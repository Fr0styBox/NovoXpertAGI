"""Timing inside one process. Called by benchmark.py.

    python measure.py forward THREADS ROUNDS PROBLEM ARMS...     all arms in one process, alternating order
    python measure.py process THREADS ARM PROBLEM                one arm, one request, with peak memory of this process
"""
import time
START = time.perf_counter()
import ctypes  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402

from common import ARMS, DEV, TILING, Engine, alternating, frozen, problem_args, require_free_machine, sha, tree_digest  # noqa: E402


def peak_memory():
    """Peak working set and peak private bytes of this very process, in MiB (Windows)."""
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in (
            "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
            "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
    counters = Counters(cb=ctypes.sizeof(Counters))
    ctypes.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    query = ctypes.windll.psapi.GetProcessMemoryInfo
    query.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    if not query(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError()
    return {"peak_working_set_mib": round(counters.PeakWorkingSetSize / 2**20, 1),
            "peak_private_mib": round(counters.PeakPagefileUsage / 2**20, 1)}


def problem_named(name):
    return next(p for p in frozen("panel.json")["problems"] if p["id"] == name)


def timed_read(engine, problem):
    """Forward time from hooks on the model. The rest of `read` is tokenising, describing and deciding."""
    reader, marks = engine.reader(problem["task"]), {}
    before = reader.model.register_forward_pre_hook(lambda m, a: marks.update(start=time.perf_counter()))
    after = reader.model.register_forward_hook(lambda m, a, o: marks.update(stop=time.perf_counter()))
    cpu, begin = time.process_time(), time.perf_counter()
    try:
        record, extra = engine.read(problem["task"], problem_args(problem))
    finally:
        end, cpu = time.perf_counter(), time.process_time() - cpu
        before.remove()
        after.remove()
    engine.last = None      # the outputs must not stay alive into the next reading
    forward = marks["stop"] - marks["start"]
    return {"forward": forward, "describe": end - begin - forward, "read": end - begin, "read_cpu": cpu}, record, extra


def seen(arm, extra, task):
    """What proves that the arm's own path ran."""
    from equality import unobserved
    why = unobserved(arm, task, extra)
    if why:
        raise SystemExit(f"{arm}: the path was not observed: {why}")


def forward(threads, rounds, name, arms):
    """All arms share one process and one set of loaded weights, so only the path differs.

    The process runs the tiling build when a tiled arm is asked for. Outside a tiling session that build
    evaluates the original expressions; run once with `--arms reference,optimized` for the clean source."""
    build = "tiling" if any(ARMS[a][2] for a in arms) else "reference"
    problem, engine = problem_named(name), Engine(build, threads)
    reader, rows, records = engine.reader(problem["task"]), {a: [] for a in arms}, set()
    for keep, arm in alternating(arms, rounds):
        engine.arm, engine.profile, engine.tiled = arm, ARMS[arm][1], ARMS[arm][2]
        times, record, extra = timed_read(engine, problem)
        seen(arm, extra, problem["task"])
        records.add(sha(json.dumps(record)))
        if keep:
            rows[arm].append(times)
    if len(records) != 1:
        raise SystemExit("the arms gave different records; no timing is reported")
    return {"mode": "forward", "problem": name, "threads": engine.torch.get_num_threads(), "build": build,
            "source": tree_digest(TILING / "src" if build == "tiling" else DEV / "src"),
            "seed": reader.seed, "rows": rows}


def process(threads, arm, name):
    began = time.perf_counter()
    engine = Engine(arm, threads)                       # imports torch
    problem = problem_named(name)
    if ARMS[arm][1]:
        from ergt import profiles  # noqa: F401
    __import__("ergt.nt3.reader" if problem["task"] == "kinship_text" else "ergt.a3.reader")
    imported = time.perf_counter()
    engine.reader(problem["task"])                      # sha256 of the checkpoint, then loading
    loaded, base = time.perf_counter(), peak_memory()
    times, record, extra = timed_read(engine, problem)
    seen(arm, extra, problem["task"])
    return {"mode": "process", "arm": arm, "problem": name, "threads": engine.torch.get_num_threads(),
            "record": sha(json.dumps(record)), "import": imported - began, "load": loaded - imported, **times,
            "in_process_total": time.perf_counter() - START, **peak_memory(),
            "peak_before_reading_mib": base["peak_working_set_mib"]}


def main():
    require_free_machine()
    if sys.argv[1] == "forward":
        result = forward(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5:])
    else:
        result = process(int(sys.argv[2]), sys.argv[3], sys.argv[4])
    print(json.dumps(result))


if __name__ == "__main__":
    main()
