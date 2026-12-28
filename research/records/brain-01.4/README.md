# Brain 01.4 with supplement 01.4R: one question, then new families

**Verdicts as recorded.** Transfer: **shown on this panel**. Better question choice: **larger gain, but the full criterion is not met**. Value of tracing itself: **unresolved**. Value of R: **unresolved**. Safe correction: **not passed**. Finished on 28 December 2026.

**Question.** Can one well-chosen question teach a rule that still helps with other families after a restart, when the teacher is gone?

**Result in plain words.** Net gain 40: 41 questions about other families became right and one right answer became wrong. Removing the rules on a copy removes every gain. Knowing all hidden rules would give 58. The selectors trace, admission and forecast chose the same question in all eight episodes, so the panel cannot say which idea is behind the gain. The lead over the separation rule is partly luck in breaking ties.

**What failed.** A receipt copied under another name kept a rule alive after the original was withdrawn, in 12 of 12 branches. [Brain 01.5](../brain-01.5/README.md) deals with this gap.

**Simulated.** Checker, families and cold start. Episodes were chosen so that a question could teach something. Candidate rules were supplied.

## Files
- [NOTE.md](NOTE.md), [results/metrics.json](results/metrics.json) and [results/score.txt](results/score.txt).
- [PLAN-14.md](PLAN-14.md), byte for byte as frozen, hash in `run/FROZEN.json`.
- `run/`: the code and the small results of the extra tests (`hole.json` is the withdrawal gap). `review/`: the recount. `kit/`, `kit4/`: gate, forecast and rival rules with tests.

## Rerun
From `kit4/`: `python -B test_bridge.py` runs offline. The panel needs the ERGT engine, its checkpoint and local story data.
