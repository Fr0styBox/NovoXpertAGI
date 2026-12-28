# LEARN02-B: where should one question be spent?

**Verdicts as recorded.** Are the chosen questions more useful on natural menus? **No**: 5 of 8 rules, 7 were needed. Transfer to other stories: **yes, 4 of 4 rules**. Restart, stale answer, withdrawal: **exact, all 68 checks**. Reader relies on its geometry: **yes**. Memory reduces questions: **yes, as any cache would** (8 against 53). Run on 27 December 2026.

**Question.** Can the graph pick the question that settles most, does the learned geometry of the reader matter, and is less help needed over time?

**Result in plain words.** The registered selector `narrow` won 5 of 8 rules against random and frequency. The score named in the original brief, `state`, did worse than a random question. The room for clever choice is small: the best possible choice gives .978 and a random one .871. When the edge weights of the reader are shuffled, all net gains vanish in all four seeds. That shows reliance and not that geometry is irreplaceable.

**True by construction.** The 48 of 48 reversals follow from the way the panel was built. The plan says so.

**Simulated.** Perfect checker, synthetic stories, exactly one missing rule. The selection policy is engineered, not learned by a network.

## Corrections
- [RESULTS-B.md](RESULTS-B.md) gives net gains of 228, 198, 210, **120** for the reader trained without edges. As the study's code counts it, answers gained minus answers lost, the fourth value is **132**. The 120 also subtracts 12 answers that became wrong. For the readers in the table both ways of counting give the same numbers, so no verdict changes.

## Files
- [PREREG-B.md](PREREG-B.md), byte for byte as frozen, hash in [FROZEN.json](FROZEN.json). It names two internal design files that are not published. It also keeps its old privacy notice.
- [RESULTS-B.md](RESULTS-B.md), the result note. [DIAGNOSTIC-LEARN01.md](DIAGNOSTIC-LEARN01.md), why LEARN01 missed its fourth rule.
- [results/](results/): `scores.json`, `menus-result.json`, `score-a.txt` (LEARN02), `score-b.txt`, `verify-final.txt`.
- The aliased rows are in [`research/data/learn02b`](../../data/README.md) under CC BY-NC 4.0: all 1,020 episodes with every arm, the journal, the question stream, the 24,000 stories of the natural menus, and the trial of the design. `python research/data/check_data.py --numbers` computes the 48 of 48, the net gains, the transfer, the 68 checks and the 8 against 53 from them. The 5 of 8 rules on natural menus are not computed there: the menus were drawn from those stories by `policy.py` and `run_b.py`, and their means are in `results/menus-result.json`.
- `panel.py`, `policy.py`, `read_b.py`, `run_b.py`, `journal_b.py`, `score_b.py`, `verify_b.py`: the code that ran.

## Rerun
Not possible from this folder alone, see [LEARN01](../learn01/README.md). `policy.py` shows the complete choice rule.
