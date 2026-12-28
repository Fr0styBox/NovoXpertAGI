"""Recompute the numbers of README.md from the rows in results/. Standard library only, no model.

    python -B recount.py           print every phrase as computed from the rows
    python -B recount.py --check   also require each phrase in README.md and the published digest of every result file

The exit code of --check is 1 if anything differs.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ACTIVE = ("D1", "D2", "D1->D2")
GEOMETRY = ("weight_cells_changed", "length_cells_changed", "topk_changes")


def load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def count(tests):
    tests = [bool(t) for t in tests]
    return f"{sum(tests)} of {len(tests)}"


def span(values, form="{:.0f}", word="to"):
    return f"{form.format(min(values))} {word} {form.format(max(values))}"


def phrases():
    """Yield (test, phrase as it must stand in README.md)."""
    # Reading in regions: median CPU time of three runs, and the peak memory of single processes.
    timing = load("e6_timing.json")["results"]
    change = {}
    for r in timing:
        change.setdefault(r["tokens"], []).append(100 * (r["split_cpu_s"] / r["full_cpu_s"] - 1))
    slower = [n for n, v in change.items() if min(v) > 0]
    faster = [n for n, v in change.items() if max(v) < 0]
    peaks = {(p["tokens"], p["mode"]): p["peak_mib"]
             for p in (load(f.name)["results"] for f in sorted(RESULTS.glob("peak_*.json")))}
    same = count(r["same_graph"] and r["same_decision"] for r in timing)
    yield "regions", f"Same facts and decision on {same}"
    yield "regions", (f"At 683 tokens peak memory fell from {peaks[683, 'full']:.0f} to {peaks[683, 'split']:.0f} MiB "
                      f"and CPU time by {span([-v for v in change[683]])} %")
    yield "regions", f"At 123 tokens it was {change[123][0]:.0f} % slower"
    yield "regions", f"slower at all {len(slower)} lengths from {span(slower)} tokens"
    yield "regions", f"still {change[221][0]:.0f} % slower at 221"
    yield "regions", "faster at " + " and ".join(str(n) for n in sorted(faster)) + " tokens"

    # One changed token: update in place against a rebuild.
    connected = load("e5_connected.json")["results"]
    edits = [e for r in connected for e in r["edits"]]
    long = [(r, e) for r in connected if r["tokens"] == 683 for e in r["edits"]]
    short = [e["rebuild_wall_s"] / e["inc_wall_s"] for r in connected if r["tokens"] < 683 for e in r["edits"]]
    yield "update", f"At 683 tokens a rebuild takes {span([e['rebuild_wall_s'] / e['inc_wall_s'] for _, e in long], '{:.1f}')} times as long"
    yield "update", f"{count(not e['diff_vs_rebuild'] for e in edits)} updates equalled a rebuild"
    yield "update", f"{count(e['restored_initial'] for e in edits if e['step'] == 'restore')} edits could be undone"
    yield "update", f"at 185 and 363 tokens {span(short, '{:.1f}')} times"
    yield "update", f"gives {span([r['build_wall_s'] / e['inc_wall_s'] for r, e in long], '{:.1f}')}"

    # New evidence about an old region.
    edge = load("e2_edge.json")["results"]
    states = [(r, r["states"][k]) for r in edge for k in ACTIVE]
    yield "evidence", f"Edge weights and links changed in {count(all(s[k] > 0 for k in GEOMETRY) for _, s in states)} cases"
    yield "evidence", f"admitted facts in {sum(s['q_events_changed'] for _, s in states)}"
    yield "evidence", (f"the decision in "
                       f"{sum(s['decision'] != r['base_decision'] or s['costs'] != r['base_costs'] for r, s in states)}")
    yield "evidence", f"The {len(states)} cases are {len(edge)} problems in {len(ACTIVE)} states"
    yield "evidence", f"equals the second in {count(r['states']['D2'] == r['states']['D1->D2'] for r in edge)}"
    yield "evidence", f"{count(s['fused_value_exact'] for _, s in states)} combined weights were the exact mean"
    yield "evidence", f"{count(s['rebuild_equal'] for _, s in states)} equalled a repeated run"

    # Memory of relations or of tokens, brought back as a field or as events.
    memory = load("e1_memory.json")["results"]
    arms = [a for r in memory for a in r["arms"].values()]
    differs = {k: [r["representation_differs"][k] for r in memory] for k in ("relational", "token")}
    yield "memory", (f"Relations separated {count(differs['relational'])} pairs of histories, "
                     f"tokens {count(differs['token'])}")
    kinds = ("token", "relational")
    field = {k: count(a[f"field_only_{k}"] == a["gold"] for a in arms) for k in kinds}
    if len(set(field.values())) == 1:
        yield "memory", f"{field['token']} cases right with either memory"
    else:
        yield "memory", f"token memory {field['token']}, relational memory {field['relational']} cases right"
    silent = all(a[f"field_only_{k}"] == a["empty"] == "abstain" for a in arms for k in kinds)
    yield "memory", "the reader abstained every time" if silent else "the reader did not always abstain"
    yield "memory", f"{count(a['imports_only'] == a['gold'] for a in arms)} right"

    # The first pilot.
    first = load("first-pilot/metrics.json")
    tests, edges = first["analysis"]["tests"], first["analysis"]["tests"]["T4"]["edge_fusions"]
    rows = tests["T3"]["rows"]
    yield "first pilot", f"{count(r['graph_equal'] and r['costs_equal'] and r['base'] == r['split'] for r in rows)} problems"
    yield "first pilot", (f"correct in {tests['T1']['matched_correct']} of {tests['T1']['paired_assignments']} "
                          f"with the field and in {tests['T1']['zero_correct']} of {tests['T1']['paired_assignments']} without it")
    yield "first pilot", f"{edges} edge weights were combined"
    failed = load("first-pilot/metrics-attempt-1.json")["candidate"]
    yield "first pilot", f"{failed['status'].replace('_', ' ')} after {failed['elapsed_s']:.0f} seconds"


def digests():
    """Yield (file, problem) for result files that differ from the digests in ../SOURCES.json."""
    listed = {f["path"]: f["sha256"] for f in
              json.loads((HERE.parent / "SOURCES.json").read_text(encoding="utf-8"))["files"]
              if f["path"].startswith("persistent-geometry/results/")}
    found = {f.relative_to(HERE.parent).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
             for f in RESULTS.rglob("*.json")}
    for path in sorted(listed.keys() | found.keys()):
        if listed.get(path) != found.get(path):
            yield path, "digest differs, file missing or not listed"


def main():
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit(__doc__)
    check = bool(sys.argv[1:])
    page = " ".join((HERE / "README.md").read_text(encoding="utf-8").split())
    bad = total = 0
    for test, phrase in phrases():
        total += 1
        missing = check and phrase not in page
        bad += missing
        print(f"{'NOT IN README' if missing else 'ok' if check else '-'}  {test}: {phrase}")
    if check:
        for path, problem in digests():
            bad += 1
            print(f"FILE  {path}: {problem}")
        print(f"{total} phrases, {bad} problems.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
