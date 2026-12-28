"""Equality runner. Each (arm, piece) is a fresh process; finished parts are kept, so a stopped run continues.

    python equality.py run     --threads 2 [--arms pinned,optimized] [--pieces a3-4,a3-8] [--weights served]
    python equality.py compare --threads 2 [--weights served]

`compare` exits 1 if a gated arm differs from the pinned core, if a part is missing, or if the optimized path was not
seen to run. `study` and `research` are reported and do not decide the exit code.
"""
import argparse
import json
import sys

from common import A3, ARMS, HERE, arm_digest, child, frozen

PIECES = ("a3-4", "a3-8", "a3-16-1", "a3-16-2", "a3-32-1", "a3-32-2", "a3-32-3", "a3-32-4", "edits", "edits-long",
          "nt3", "refusals")
OUT = HERE / "results" / "equality"
NO_COUNTERPART = {("study", "nt3"): "the study core has no kinship reader",
                  ("study", "refusals"): "input checks belong to the pinned reader shell in this arm",
                  ("research", "refusals"): "the research code has no input check of this kind"}


def part(arm, piece, threads, weights):
    return OUT / f"{weights}-t{threads}" / f"{arm}--{piece}.json"


def run(args):
    for piece in args.pieces:
        for arm in args.arms:
            if (arm, piece) in NO_COUNTERPART:
                continue
            path = part(arm, piece, args.threads, args.weights)
            if path.exists() and json.loads(path.read_text())["source"] == arm_digest(arm):
                continue
            result = child("dump.py", arm, piece, args.threads, args.weights)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(result, indent=1) + "\n", newline="\n")
            print(f"{arm:17}{piece:12}{len(result['rows']):3} problems {result['seconds']:7.1f} s", flush=True)
    return 0


def difference(a, b, research):
    """Names of what differs between two rows. Empty means bitwise equal."""
    if "refused" in a or "refused" in b:
        return [] if a.get("refused") == b.get("refused") else ["refusal"]
    names = sorted(k for k in a["outputs"].keys() | b["outputs"].keys() if a["outputs"].get(k) != b["outputs"].get(k))
    if research:
        keep = b["decision"].keys()
        return names + ([] if {k: a["decision"][k] for k in keep} == b["decision"] else ["decision"])
    return names + [k for k in ("record", "native") if a[k] != b[k]]


def unobserved(arm, task, row):
    """Why this row does not show that the arm's own path ran, or None."""
    if "refused" in row:
        return None
    profile = row.get("profile")
    if "optimized" in arm:
        wanted = (("OPTIMIZED", False, True) if task == A3 else ("REFERENCE", False, False))
        if (profile["used"], profile["fallback"], profile["closure_calls"] > 0) != wanted:
            return f"profile record {profile}"
        if task != A3 and profile["reason"] != "no_closure_on_nt3_path":
            return f"reason {profile['reason']}"
    elif arm in ("reference", "tiling") and (profile["used"], profile["closure_calls"]) != ("REFERENCE", 0):
        return f"profile record {profile}"
    if "tiling" in arm and (row["pair_sites"] != ["condition_distance", "identity_distance"]
                            or not row["tiles"]["tile_calls"] or row["tiles"]["lean_returns"]):
        return f"tiles {row['tiles']} {row['pair_sites']}"
    return None


def across_threads(args):
    """Reported, not judged: does the thread count alone change any output of the pinned core?"""
    same = different = 0
    for piece in args.pieces:
        files = [part("pinned", piece, threads, args.weights) for threads in (1, 2)]
        if all(f.exists() for f in files):
            one, two = (json.loads(f.read_text())["rows"] for f in files)
            for name in one.keys() & two.keys():
                changed = bool(difference(one[name], two[name], False))
                same, different = same + (not changed), different + changed
    return {"equal": same, "different": different}


def compare(args):
    rule = frozen("tolerance.json")
    tasks = {p["id"]: p["task"] for p in frozen("panel.json")["problems"]}
    wanted = {}
    for p in frozen("panel.json")["problems"]:
        wanted.setdefault(p["piece"], set()).add(p["id"])
    failed, report = False, {"threads": args.threads, "weights": args.weights, "rule": rule["rule"], "arms": {}}
    for arm in args.arms:
        if arm == "pinned":
            continue
        gated, sums = arm in rule["gate"], {"gated": arm in rule["gate"], "problems": 0, "equal": 0, "output_fields": 0}
        problems = {"different": {}, "not_observed": {}, "missing": [], "not_comparable": {}}
        for piece in args.pieces:
            if (arm, piece) in NO_COUNTERPART:
                problems["not_comparable"][piece] = NO_COUNTERPART[arm, piece]
                continue
            files = [part(name, piece, args.threads, args.weights) for name in ("pinned", arm)]
            if not all(f.exists() for f in files):
                problems["missing"].append(piece)
                continue
            base, other = (json.loads(f.read_text()) for f in files)
            same_run = all(r["complete"] and r["threads"] == args.threads and r["source"] == arm_digest(r["arm"]) for r in (base, other))
            if not same_run or base["torch"] != other["torch"] or base["rows"].keys() != wanted[piece] or other["rows"].keys() != wanted[piece]:
                problems["missing"].append(f"{piece} (incomplete or from other sources)")
                continue
            for name, a in base["rows"].items():
                b, sums["problems"] = other["rows"][name], sums["problems"] + 1
                names = difference(a, b, arm == "research")
                sums["output_fields"] += len(a.get("outputs", ()))
                sums["equal"] += not names
                if names:
                    problems["different"][name] = names
                why = unobserved(arm, tasks[name], b)
                if why:
                    problems["not_observed"][name] = why
        report["arms"][arm] = {**sums, **{k: v for k, v in problems.items() if v}}
        failed |= gated and bool(problems["different"] or problems["not_observed"] or problems["missing"])
    report["pieces"] = args.pieces
    report["pinned_one_against_two_threads"] = across_threads(args)
    report["gate"] = "failed" if failed else "passed"
    path = OUT / f"compare-{args.weights}-t{args.threads}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=1) + "\n", newline="\n")
    print(json.dumps(report, indent=1))
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("run", "compare"))
    parser.add_argument("--threads", type=int, choices=(1, 2), required=True)
    parser.add_argument("--weights", choices=("served", "neighbour", "study_config"), default="served")
    parser.add_argument("--arms", type=lambda s: s.split(","), default=None)
    parser.add_argument("--pieces", type=lambda s: s.split(","), default=None)
    args = parser.parse_args()
    # Other weights exist only to compare the study core with the pinned core.
    args.arms = args.arms or (list(ARMS) if args.weights == "served" else ["study", "pinned"])
    args.pieces = args.pieces or (list(PIECES) if args.weights == "served" else ["a3-4", "a3-16-1"])
    if set(args.arms) - set(ARMS) or set(args.pieces) - set(PIECES):
        parser.error("unknown arm or piece")
    return {"run": run, "compare": compare}[args.action](args)


if __name__ == "__main__":
    sys.exit(main())
