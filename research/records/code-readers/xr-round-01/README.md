# XR Round 01 (clean summary)

**Verdict as recorded:** the first crossed reading screen **failed in all four cells**. A plain parser reads far more real code than the learned reader. December 2026, between [Seed 02](../seed-02/README.md) and [XR Control 01](../xr-control-01/README.md).

This page is a summary written for publication. The original notes are not here.

**Question.** Does training on several ways to write the same condition let the reader understand a way it has not seen? And what can any of our readers do with real functions?

**Result, learned reader.** On held-out forms it found the condition in 9, 0, 0 and 0 of 24 rows (two forms, two seeds) and gave 0 exact graphs. On forms it had been trained on it located all 48 conditions but predicted one constant effect, which is the right effect in 24 / 24 of 48.

**Result, real functions.** Of 200 functions sampled from Python's standard library, the narrow profile for "keep one record per key" read 0. A value-flow reader, which is **an ordinary parser and not ERGT**, read 199 and agreed with the interpreter's bytecode on 21,844 of 21,851 uses. Of 16 readings by the learned reader 0 were usable. Planning on mixed evidence passed 10 of 10 hand-written tests.

**What it changed.** The next studies looked for the failing part before training more. Readings are now admitted only with independent support, and code is read by a parser until a learned reader earns the place.

**Limits.** Too few training updates remains another explanation. The parser was repaired on the same kind of sample and follows values, not behaviour. AI agents reviewed the round, no person did. The large follow-up study of 50 to 70 CPU hours was never run.

**Files.** `results/scores.rows.json` has one row for each run and test case of the learned reader: set, gate kind and what was right. `results/scores.json` has the totals, the screens and the seed pairs. The cases are synthetic. The generator `gen3.py`, the training and the scorer `score3.py` are in [shared-code](../shared-code/README.md). **Check.** `python -B ../recount.py --check` recomputes the numbers of this page from the rows. The rows of the census of library functions are not here, so its numbers are quoted and not recomputed.

**Rerun.** The screen cannot be rerun from here, because the trained readers are not published. The parser and its check come to this repository with the evidence-and-flow change, as `adapters/readers/flow.py` and `scripts/flow_check.py`.
