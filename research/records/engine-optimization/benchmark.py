"""Benchmark runner: one warm-up, then five rounds in alternating order. Medians and ranges, never sums of gains.

    python benchmark.py forward                forward and describe time, all arms in one process per input
    python benchmark.py process                import, load, forward, describe and peak memory, fresh process each time
    python benchmark.py request --library DIR --commit SHA
                                               the whole worker request, today's home against v2 with each profile

Options: --threads 2 --rounds 5 --arms a,b --problems x,y. Results go to results/benchmark/. Run it on a quiet machine
and only after equality.py has passed for the same sources.
"""
import argparse
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from common import A3, HERE, HOME_V1, PYTHON, alternating, child, frozen, require_free_machine
from worker_tools import ask, make_home

OUT = HERE / "results" / "benchmark"
TIMED = ("reference", "optimized", "tiling", "tiling_optimized")
# About 123, 159 and 683 to 719 tokens, a 16-hop problem between them, and two stories.
PROBLEMS = ("corridor-4-typed", "corridor-4-action", "corridor-16-typed", "corridor-32-action", "story-01", "story-12")


def summary(values):
    return {"median": statistics.median(values), "min": min(values), "max": max(values), "values": values}


def table(rows, baseline):
    """rows: arm -> list of {phase: seconds}. The verdict looks only at whether the ranges overlap."""
    out = {}
    for arm, runs in rows.items():
        out[arm] = {phase: summary([r[phase] for r in runs]) for phase in runs[0]}
    for arm in out:
        if arm == baseline:
            continue
        for phase, mine in out[arm].items():
            base = out[baseline][phase]
            mine["median_ratio_to_" + baseline] = mine["median"] / base["median"] if base["median"] else None
            mine["ranges"] = ("lower" if mine["max"] < base["min"] else "higher" if mine["min"] > base["max"] else "overlap")
    return out


def run_forward(args):
    for name in args.problems:
        result = child("measure.py", "forward", args.threads, args.rounds, name, *args.arms, timeout=1800)
        save(args, f"forward-{name}-{result['build']}", {**result, "rows": table(result["rows"], args.arms[0])})


def run_process(args):
    phases = ("import", "load", "forward", "describe", "read", "read_cpu", "in_process_total", "peak_working_set_mib",
              "peak_private_mib", "peak_before_reading_mib")
    for name in args.problems:
        rows, records = {a: [] for a in args.arms}, set()
        for keep, arm in alternating(args.arms, args.rounds):
            result = child("measure.py", "process", args.threads, arm, name)
            records.add(result["record"])
            if keep:
                rows[arm].append({p: result[p] for p in phases})
        if len(records) != 1:
            sys.exit(f"{name}: the arms gave different records; no timing is reported")
        save(args, f"process-{name}", {"mode": "process", "problem": name, "threads": args.threads, "rows": table(rows, args.arms[0])})


def run_request(args):
    """Seconds from starting the worker to its complete answer, as the application starts it."""
    problems = {p["id"]: p for p in frozen("panel.json")["problems"]}
    with tempfile.TemporaryDirectory() as folder:
        homes = {"v1": HOME_V1}
        for profile in ("REFERENCE", "OPTIMIZED"):
            homes["v2_" + profile.lower()] = make_home(Path(folder) / profile, args.library, args.commit, profile)
        for name in args.problems:
            rows, readings = {h: [] for h in homes}, set()
            for keep, home in alternating(list(homes), args.rounds):
                require_free_machine()
                begin = time.perf_counter()
                answer = ask(homes[home], problems[name])
                seconds = time.perf_counter() - begin
                if answer["status"] != "proposed":
                    sys.exit(f"{home} {name}: {answer['status']} {answer['reason']}; nothing is compared")
                used = answer["reader"].get("profile", {}).get("used")
                if home == "v2_optimized" and used != ("OPTIMIZED" if problems[name]["task"] == A3 else "REFERENCE"):
                    sys.exit(f"{name}: profile used {used}")
                readings.add(json.dumps(answer["reading"], sort_keys=True))
                if keep:
                    rows[home].append({"request": seconds})
            if len(readings) != 1:
                sys.exit(f"{name}: the homes gave different readings; no timing is reported")
            save(args, f"request-{name}", {"mode": "request", "problem": name, "threads": 2, "library": args.library,
                                           "commit": args.commit, "rows": table(rows, "v1")})


def save(args, name, result):
    OUT.mkdir(parents=True, exist_ok=True)
    cpu = subprocess.run([PYTHON, "-c", "import platform,torch;print(platform.processor(),'| torch',torch.__version__)"],
                         capture_output=True, text=True).stdout.strip()
    result["machine"], result["rounds"] = cpu, args.rounds
    (OUT / f"{name}-t{result['threads']}.json").write_text(json.dumps(result, indent=1) + "\n", newline="\n")
    for arm, phases in result["rows"].items():
        shown = {p: (round(v["median"], 3), round(v["min"], 3), round(v["max"], 3), v.get("ranges", "baseline"))
                 for p, v in phases.items() if p in ("forward", "describe", "import", "load", "request", "peak_working_set_mib")}
        print(name, arm, shown, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=("forward", "process", "request"))
    parser.add_argument("--threads", type=int, choices=(1, 2), default=2)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--arms", type=lambda s: s.split(","), default=list(TIMED))
    parser.add_argument("--problems", type=lambda s: s.split(","), default=list(PROBLEMS))
    parser.add_argument("--library")
    parser.add_argument("--commit")
    args = parser.parse_args()
    if set(args.arms) - set(TIMED):
        parser.error(f"arms: {TIMED}")
    if args.mode == "request" and not (args.library and args.commit):
        parser.error("request needs --library and --commit of a clean checkout")
    {"forward": run_forward, "process": run_process, "request": run_request}[args.mode](args)


if __name__ == "__main__":
    main()
