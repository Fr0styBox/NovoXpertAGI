# Brain 01.7: repair a lesson that is half wrong

**Verdict as recorded: do not expand. Repair next.** The frozen rule for expansion was not met. Run on 28 December 2026.

**Question.** A lesson holds one right and one wrong rule. After a contradiction, can the graph relearn the disputed part from two fresh families?

**Result in plain words.** Four of four twin pairs gained and none lost: relearning (R) gives 274 right answers on mixed lessons against 234 without replacement (V). But R also made two new wrong answers and the rule allows none. Both come from one misread story. In 4 of 11 mixed lessons the question exposed only the good half, the reply was YES, and the wrong rule stayed in service. If one common checker is wrong, relearning a clean lesson is worse than never learning.

**Simulated.** All replies and all checker errors. Synthetic families. Siblings repeat across lessons, so the unit is four pairs on one reader seed.

**Limits.** The gate counts families and not checkers. Arms E, E+ and C are the project's own additions, and the case where E can hurt never occurred here. [Brain 01.8](../brain-01.8/README.md) tests it.

## Files
- [NOTE.md](NOTE.md), [results/](results/) with metrics and store checks.
- [PLAN-17.md](PLAN-17.md), byte for byte as frozen. `run/FROZEN.json` was written at 03:14:29 on 28 December 2026. `run/FROZEN-CHECK.json`, at 03:21:06, compared 50 files and found 0 changed.
- [LEDGER.jsonl](LEDGER.jsonl): every start and stop with time.
- `run/`: the code as it ran. `review/`: the recount and the look at losses. `kit/`: rules with tests. `export/`: the portable replay of the complete return.

## Rerun
From `kit/`: `python -B test_diagnosis.py` runs offline. `export/replay.py` recomputes the whole decision chain without a model, but only next to the row files listed in [DATA.md](../DATA.md).
