"""Recompute the numbers of sections 2 and 3 of README.md. Standard library only, no model.

    python -B recount.py           print every phrase as computed from the files
    python -B recount.py --check   also require each phrase in README.md and the published digest of every result file

Section 2 has totals only (one-rule/). Section 3 has one row for each report (test-2/runs/). Section 1 belongs to the
separate ERGT study and is not recomputed here. The exit code of --check is 1 if anything differs.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("NAIVE", "v1_STRUCT", "v2_STRUCT", "v2_LEX", "v2_GOLD")


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def span(values, word="to"):
    low, high = min(values), max(values)
    return str(low) if low == high else f"{low} {word} {high}"


def one_rule():
    data = load("one-rule/totals.json")
    ergt = {k: v for k, v in data["recipients"].items() if k.startswith("ergt_identity/")}
    size = {v["n"] for v in data["recipients"].values()}
    yield (f"made {span([v['correct_lesson'] - v['correct_gap'] for v in ergt.values()])} more of {span(size)} stories right per ERGT seed, "
           f"with {span([v['wrong_accept_lesson'] - v['wrong_accept_gap'] for v in ergt.values()])} more wrong acceptances")
    back, of = (sum(v[k] for v in data["recipients"].values()) for k in ("withdrawal_equals_gap", "n"))
    yield f"Withdrawal returned {back:,} of {of:,} decisions exactly"
    new = [v for k, v in data["by_wording"].items() if k.startswith("ergt_identity/")]
    before = {v["novel:need"] - v.get("novel:need_gap_abstain", 0) - v.get("novel:need_gap_wrong", 0) for v in new}
    yield (f"On {span([v['novel:need'] for v in new])} stories in unseen wording {span([v['novel:need_lesson_correct'] for v in new])} became right, "
           f"from {'none' if before == {0} else span(before)}")
    s = data["search_for_the_missing_rule"]["ergt_identity"]
    yield (f"named the missing rule in {100 * s['T_hit'] / s['affected']:.1f} % of changed decisions, "
           f"a simple frequency rule in {100 * s['H_hit'] / s['affected']:.1f} %")


def test_2():
    runs = [load(f.relative_to(HERE).as_posix()) for f in sorted((HERE / "test-2" / "runs").glob("*/result.json"))]
    count = {}
    for r in runs:
        for panel, p in r["panels"].items():
            for arm in ARMS:
                c = count[r["kind"], r["seed"], panel, arm] = Counter()
                for case in p["cases"]:                       # an answer that the reference does not give is a wrong acceptance
                    c["right" if case[arm] == case["gold"] else "abstained" if case[arm] == "ABSTAIN" else "wrong"] += 1
                stored = [p.get(f"{arm}:{k}", 0) for k in ("correct", "wrong_accept", "abstain")]
                if stored != [c["right"], c["wrong"], c["abstained"]]:
                    yield f"stored totals differ from the rows: {r['kind']} {r['seed']} {panel} {arm}"
    kinds = sorted({r["kind"] for r in runs})
    of = lambda kind, panel, arm, what: [v[what] for (k, _, p, a), v in count.items() if (k, p, a) == (kind, panel, arm)]
    name = {"ergt": "ERGT", "tf": "Transformer"}
    other = next(k for k in kinds if k != "ergt")
    base = {what: span(of("ergt", "B_shared", "NAIVE", what) + of(other, "B_shared", "NAIVE", what)) for what in ("wrong", "right")}
    yield (f"wrong acceptances fell from {base['wrong']} to between {span(of('ergt', 'B_shared', 'v2_STRUCT', 'wrong'), 'and')} with the ERGT reader, "
           f"and to between {span(of(other, 'B_shared', 'v2_STRUCT', 'wrong'), 'and')} with a Transformer reader")
    yield (f"Right answers moved from {base['right']} to {span(of('ergt', 'B_shared', 'v2_STRUCT', 'right'), 'or')}, "
           f"and to between {span(of(other, 'B_shared', 'v2_STRUCT', 'right'), 'and')}")
    fired = sum(r["panels"]["B_shared"]["lex_fires"] for r in runs)
    yield "Finding lessons by shared words never fired there" if not fired else f"shared words fired {fired} times"
    yield f"on {span([r['panels']['A_dev']['lex_fires'] for r in runs])} of 300 reports"
    exact = lambda panel: [sum(c["graph_exact"] for c in r["panels"][panel]["cases"]) for r in runs]
    yield f"({span(exact('A_dev'))} exact graphs of 300, 240 needed)"
    yield f"{span(exact('B_para'))} exact graphs of 300 on unseen phrasing"
    yield f"wrong acceptances there stay at {span(of('ergt', 'B_para', 'v2_STRUCT', 'wrong') + of(other, 'B_para', 'v2_STRUCT', 'wrong'))}, against {span(of('ergt', 'B_para', 'NAIVE', 'wrong'))} without a lesson"
    same = all(c["v1_STRUCT"] == c["v2_STRUCT"] for r in runs for p in r["panels"].values() for c in p["cases"])
    decisions = sum(len(p["cases"]) for r in runs for p in r["panels"].values())
    yield (f"the refined lesson gave the same decision as the first one in all {decisions:,} cases" if same else
           f"the refined lesson changed decisions in {sum(c['v1_STRUCT'] != c['v2_STRUCT'] for r in runs for p in r['panels'].values() for c in p['cases'])} of {decisions:,} cases")


def digests():
    """Yield (file, problem) for result files that differ from the digests in ../SOURCES.json."""
    inside = ("kinship-reading/test-2/", "kinship-reading/one-rule/")
    listed = {f["path"]: f["sha256"] for f in json.loads((HERE.parent / "SOURCES.json").read_text(encoding="utf-8"))["files"]
              if f["path"].startswith(inside)}
    found = {f.relative_to(HERE.parent).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
             for d in inside for f in (HERE.parent / d).rglob("*") if f.is_file() and f.suffix != ".pyc"}
    for path in sorted(listed.keys() | found.keys()):
        if listed.get(path) != found.get(path):
            yield path, "digest differs, file missing or not listed"


def main():
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit(__doc__)
    check = bool(sys.argv[1:])
    page = " ".join((HERE / "README.md").read_text(encoding="utf-8").split())
    bad = total = 0
    for section, phrases in (("one restored rule", one_rule), ("test 2", test_2)):
        for phrase in phrases():
            total += 1
            missing = check and phrase not in page
            bad += missing
            print(f"{'NOT IN README' if missing else 'ok' if check else '-'}  {section}: {phrase}")
    if check:
        for path, problem in digests():
            bad += 1
            print(f"FILE  {path}: {problem}")
        print(f"{total} phrases, {bad} problems.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
