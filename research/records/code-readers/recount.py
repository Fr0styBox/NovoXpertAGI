"""Recompute the numbers of the summary pages in this folder from the rows in <study>/results/. Standard library only, no model.

    python -B recount.py           print every phrase as computed from the rows
    python -B recount.py --check   also require each phrase in the README.md of its study, and the published digest of every result file

The exit code of --check is 1 if anything differs. rerun.py goes further for four studies: it runs their code again.
"""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEEDS = ("22201", "22202")


def load(name):
    text = (HERE / name).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()] if name.endswith(".jsonl") else json.loads(text)


def count(tests):
    tests = [bool(t) for t in tests]
    return f"{sum(tests)} of {len(tests)}"


def slash(values):
    return " / ".join(str(v) for v in values)


def groups(rows, right):
    """How many groups have every row right."""
    out = defaultdict(list)
    for r in rows:
        out[r["quartet"]].append(right(r))
    return count(all(v) for v in out.values())


def induce():
    runs = load("induce-01/results/runs.json")
    truth = {"H1": [1], "H2": [2]}
    base = lambda name, field: [r["baselines"][name][field] for r in runs]
    yield f"{count(r['lesson']['missing_roles'] == truth[r['history']] for r in runs)} runs found the role"
    if len({(r["validation"]["correct"], r["validation"]["cases"]) for r in runs}) == 1:
        yield "passed {correct} of {cases} fresh checks".format(**runs[0]["validation"])
    else:
        yield "the runs differ in their fresh checks"
    asked = sum(t["step"] == "question" for r in runs for t in r["trace"])
    single = "ask_each_context_alone"
    yield f"Asking about each context alone is right in {count(base(single, 'correct'))}, with {sum(base(single, 'questions'))} questions instead of {asked}"
    yield f"A fixed answer is right in {count(base('fixed_template_first_context', 'correct'))}"
    yield f"{count(c['no_lesson'] for r in runs for c in r['controls'].values())} controls gave no lesson"


def live_fact():
    runs = load("live-fact-01/results/result.json")
    yield f"The missing role was right in {count(r['score']['role_correct'] and r['score']['probe_correct'] for r in runs)} runs"
    restarts = [s for r in runs for s in r["log"] if "recovery" in s]
    yield f"{count(s['recovery'] == 'recovered_pending' and s['same_id'] and s['spent_unchanged'] for s in restarts)} restarts recovered the stored question without a second charge"
    yield f"withdrawal of the decisive answer removed the candidate in {count(not r['controls']['decisive_answer_withdrawn']['live'] for r in runs if 'controls' in r)}"
    used = defaultdict(set)
    for r in runs:
        used[r["history"]].add(r["after"]["spent"])
    first = [next(r for r in runs if r["history"] == h) for h in sorted(used)]
    yield f"needs the same {sum(r['after']['spent'] for r in runs if r['variant'] == first[0]['variant'])} checks"
    yield f"The product abstained in {count(r[k]['normal_consumer']['verdict'] == 'abstain' for r in runs for k in ('before', 'after') if k in r)} requests"


def bridge():
    out, first = load("bridge-01/results/out.json"), load("bridge-01/results/out-first-run.json")
    preview = lambda arm, policy: [s for s in SEEDS for r in out["table"]
                                   if (r["seed"], r["source"], r["arm"], r["policy"]) == (s, "W1", arm, policy) and r["eligible_preview"] and r["preview_validated_by_execution"]]
    yield f"readout J gives a verified preview on the defect case in {len(preview('J', 'candidate'))} of 2 seeds"
    yield f"the original readout F in {len(preview('F', 'candidate'))} of 2"
    yield f"Without the check there is no preview in {count(r['eligible_preview'] is None for r in out['table'] if r['policy'] == 'unchanged')} rows"
    only = sorted(set(preview("J", "candidate")) - set(preview("F", "candidate")))
    yield f"J itself adds one case (seed {only[0]})" if len(only) == 1 else f"J adds {len(only)} cases"
    yield f"{count(c['pass'] for c in out['controls'].values())} controls pass"
    yield f"matched a clean journal in {count(r['matches_clean_journal'] for r in first['rollback'].values())} seeds"
    yield f"and in {count(r['matches_clean_journal'] for r in out['rollback'].values())} after the fix"
    yield f"The paired table is {'the same' if first['table'] == out['table'] else 'different'} in both"


def transfer():
    score = load("transfer-01/results/score.json")
    rows = [r for p in score.values() for r in p["table"]]
    expected = [r["preview"] == (r["case"] == "defect" and r["arm"] == "B2") for r in rows]
    yield f"exposed the defect in {count(p['gain_on_defect'] for p in score.values())} pairings"
    yield f"{'no' if not sum(p['false_previews'] for p in score.values()) else 'some'} false preview and {'no' if not any(p['negative_transfer'] for p in score.values()) else 'some'} negative transfer in {count(expected)} decisions"
    back = [c for p in ("pair1", "pair2") for c in load(f"transfer-01/results/{p}/B/restart.json").values()]
    yield f"B matched a clean state in {count(c['matches_clean_no_lesson'] and not c['active_claims'] for c in back)}"
    old = [c for p in ("pair1", "pair2") for c in load(f"transfer-01/results/{p}/B/withdraw.json").values()]
    yield f"refused the old lesson in {count(c['replay_of_old_lesson'] == 'stale' for c in old)}"
    sizes = {(HERE / f"transfer-01/results/{p}/A/outbox.json").stat().st_size for p in ("pair1", "pair2")}
    yield f"The message has {slash(sorted(sizes))} bytes"


def seed_02():
    first, full = load("seed-02/results/scores.json"), load("seed-02/results/scores-complete.json")
    for table in (first, full):
        total = {tuple(sum(s[f] for s in r["sets"].values()) for f in ("exact", "n")) for r in table["runs"].values()}
        yield f"All {len(table['runs'])} runs reach " + " or ".join("{} of {}".format(*x) for x in sorted(total))
    names = {"dev": "familiar forms {}", "s01_trained": "rows of Seed 01 {}", "s01_renamed": "renamed rows of Seed 01 {}", "order": "changed order {}",
             "s01_contrast": "changed order and control flow together {}", "flow": "changed control flow {}"}
    for key, form in names.items():
        cell = {(r["sets"][key]["exact"], r["sets"][key]["n"]) for r in full["runs"].values()}
        yield form.format(" or ".join("{} of {}".format(*x) for x in sorted(cell)))
    yield "Edge effect {} and {}".format(*(full["edge_effect_A1_minus_A2_heldout_exact"]["per_seed"][s] for s in SEEDS))
    lost = lambda t: t["runs"]["A1-22202"]["intervention"]["intact_only_exact"]
    yield f"loses {lost(full)} exact rows when its edges are permuted, instead of {lost(first)}"
    yield f"it loses {full['runs']['A1-22201']['intervention']['intact_only_exact']} of its exact rows when they are permuted"


def xr_round():
    rows, scores = load("xr-round-01/results/scores.rows.json"), load("xr-round-01/results/scores.json")
    cells = [[r for r in rows[f"diverse-A1-{s}"].values() if r["set"] == f"challenge_{form}"] for form in "AB" for s in SEEDS]
    assert {len(c) for c in cells} == {24}
    found = [sum(r["condition"] for r in c) for c in cells]
    yield "it found the condition in {}, {}, {} and {} of 24 rows".format(*found)
    yield f"gave {sum(r['graph'] for c in cells for r in c)} exact graphs"
    dev = [[r for r in rows[f"diverse-A1-{s}"].values() if r["set"] == "dev"] for s in SEEDS]
    yield f"it located all {len(dev[0])} conditions" if all(r["condition"] for d in dev for r in d) else "it missed conditions"
    yield f"the right effect in {slash(sum(r['effect'] for r in d) for d in dev)} of 48"
    same = all(len({r["keep_first"] for r in d if r["effect"]}) == 1 for d in dev)
    yield "one constant effect" if same else "more than one effect"
    failed = [not v["passed"] for s in SEEDS for v in scores["runs"][f"diverse-A1-{s}"]["screen"].values()]
    yield "**failed in all four cells**" if len(failed) == 4 and all(failed) else "did not fail everywhere"


def xr_head():
    panel, train = load("xr-head-01/results/panel-rows.jsonl"), load("xr-head-01/results/training-rows.jsonl")
    label = {"F": "F, original", "T": "T, original output rows refitted", "A": "A, additive", "J": "J, joint"}
    right = lambda r, s, a: r["answers"][s][a]["condition_right"] and r["answers"][s][a]["effect"] == r["reference"]
    for a, name in label.items():
        links = [sum(r["answers"][s][a]["links_right"] for r in train) for s in SEEDS]
        rows = [sum(right(r, s, a) for r in panel) for s in SEEDS]
        full = [groups(panel, lambda r: right(r, s, a)).split(" of ")[0] for s in SEEDS]
        yield f"| {name} | {slash(links)} | {slash(rows)} | {slash(full)} |"
    yield f"Training links, of {2 * len(train)}"
    yield f"{sum(r['like_a_training_row'] for r in panel)} of the {len(panel)} panel rows equal a training row"
    new = [r for r in panel if not r["like_a_training_row"]]
    yield "On the other {} J is right in {} and F in {}".format(len(new), *(slash(sum(right(r, s, a) for r in new) for s in SEEDS) for a in "JF"))
    yield f"Whole training graphs are exact for {slash(sum(r['answers'][s]['J']['graph_exact'] for r in train) for s in SEEDS)} of {len(train)}"
    use = [c["with_head"]["usable"] for s in SEEDS
           for c in load("xr-head-01/results/bridge.json")[s].values() if isinstance(c, dict)]
    yield f"usable bindings {sum(use)}"


def ai_review():
    rows = load("ai-review-01/results/contrast-rows.jsonl")
    per = []
    for s in SEEDS:
        given = [r for r in rows if r["answers"][s] != "abstain"]
        per.append((len(given), sum(r["answers"][s] == r["reference"] for r in given), groups(rows, lambda r: r["answers"][s] == r["reference"])))
    if len(set(per)) == 1:
        yield "each seed answered {}, got {} right and completed {} quartets".format(*per[0])
    else:
        yield f"the seeds differ: {per}"
    words = {(r["operator"], r["answers"][s]) for r in rows for s in SEEDS if r["answers"][s] != "abstain"}
    yield "Every answer followed the operator alone" if words == {("in", "present"), ("not in", "absent")} else f"answers by operator: {sorted(words)}"
    probe = load("ai-review-01/results/probe.json")
    cell = lambda arm, panel: "{} of {}".format(*probe[arm][panel]["correct"])
    yield f"familiar distances ({cell('ergt', 'near')})"
    yield f"longer ones ({cell('ergt', 'far')}"
    lines = load("ai-review-01/results/curriculum-rows.jsonl")
    names = {"ergt": "Frozen ERGT, small head", "control": "Word-window control", "ergt_perm": "ERGT, edges permuted, head refitted",
             "abstract_control": "Word-window control without names", "ergt_random": "Untrained ERGT", "ergt_head_on_perm": "ERGT, edges permuted, head not refitted"}
    for arm, name in names.items():
        got = [sum(r["answers"][arm] == r["reference"] for r in lines if r["split"] == s) for s in ("dev_length", "test_length", "test_topology", "test_syntax")]
        yield f"| {name} | " + " | ".join(map(str, got)) + " |"


def seed_brain_02():
    rows, groups_ = (load("seed-brain-02/results/counts.json")[k] for k in ("rows", "groups"))
    yield f"{rows['direct_same_names']} rows in {groups_['direct_same_names']} groups match directly"
    for key, name in (("add_member_absent", "Add member, item absent"), ("add_member_present", "Add member, item present"),
                      ("write_key_absent", "Write key, item absent"), ("write_key_present", "Write key, item present")):
        yield f"| {name} | {rows.get(key, 0)} | {groups_.get(key, 0)} |"


def seed_brain_03():
    c = load("seed-brain-03/results/counts.json")
    pairs = c["aggregate"]["direct_pairs"]
    yield f"{sum(pairs.values())} direct pairs in {c['aggregate']['expanded_by_group']['strict_total']} groups"
    absent = sum(v for k, v in pairs.items() if k.endswith("_absent"))
    kind = defaultdict(list)
    for k, v in pairs.items():
        kind[k.rsplit("_", 1)[0]].append(v)
    n = sum(pairs.values())
    whole = c["aggregate"]["syntactic_agreement"]
    for name, hit, key in (("Always absent", absent, "constant_absent"), ("By update kind only, ignoring the condition", sum(map(max, kind.values())), "kind_only")):
        g = whole[key]["all_pairs_in_group"]
        yield f"| {name} | {hit} of {n} ({100 * hit / n:.1f} %) | {g['matching']} of {g['total']} |"
    yield f"adds {pairs['augment_key_present'] + pairs['augment_key_absent']} pairs and {'no new group' if not c['augmentation']['net_new_groups'] else 'new groups'}"


STUDIES = {"seed-02": seed_02, "xr-round-01": xr_round, "xr-head-01": xr_head, "bridge-01": bridge, "transfer-01": transfer, "induce-01": induce,
           "live-fact-01": live_fact, "seed-brain-02": seed_brain_02, "seed-brain-03": seed_brain_03, "ai-review-01": ai_review}


def digests():
    """Yield (file, problem) for result files that differ from the digests in ../SOURCES.json."""
    listed = {f["path"]: f["sha256"] for f in json.loads((HERE.parent / "SOURCES.json").read_text(encoding="utf-8"))["files"]}
    inside = tuple(f"code-readers/{s}/results/" for s in STUDIES)
    listed = {p: d for p, d in listed.items() if p.startswith(inside)}
    found = {f.relative_to(HERE.parent).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
             for s in STUDIES for f in (HERE / s / "results").rglob("*") if f.is_file()}
    for path in sorted(listed.keys() | found.keys()):
        if listed.get(path) != found.get(path):
            yield path, "digest differs, file missing or not listed"


def main():
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit(__doc__)
    check = bool(sys.argv[1:])
    bad = total = 0
    for study, phrases in STUDIES.items():
        page = " ".join((HERE / study / "README.md").read_text(encoding="utf-8").split())
        for phrase in phrases():
            total += 1
            missing = check and phrase not in page
            bad += missing
            print(f"{'NOT IN README' if missing else 'ok' if check else '-'}  {study}: {phrase}")
    if check:
        for path, problem in digests():
            bad += 1
            print(f"FILE  {path}: {problem}")
        print(f"{total} phrases, {bad} problems.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
