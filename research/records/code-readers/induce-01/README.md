# Induce 01

**Verdict as recorded:** success as the brief defines it, at the integrated experimental level. A simple rule does equally well.

**Question.** With the same code and the same first failure, do different verified answers lead to different lessons?

**Result.** 4 of 4 runs found the role that the evidence points to and passed 14 of 14 fresh checks. Withdrawing the decisive answer brought the ambiguity back. Asking about each context alone is right in 4 of 4, with 8 questions instead of 6. A fixed answer is right in 2 of 4. 16 of 16 controls gave no lesson. Validation then asked about every combination, so there is no practical saving.

**Simulated.** The answers come from a synthetic oracle. Roles and the family of possible keys were given. Two scenarios.

**Files.** [PREREGISTRATION.md](PREREGISTRATION.md) (before readings and labels), [NOTE.md](NOTE.md), [metrics.json](metrics.json) and the code. `results/readings.json` holds the frozen ERGT readings of the synthetic code, and `results/runs.json` the outcome of every run.

**Rerun.** `python -B ../rerun.py induce-01` runs the study again from the stored readings and compares every value. It needs no model. `python -B test_induce.py` tests the induction alone. **Check.** `python -B ../recount.py --check` recomputes the numbers of this page from the rows.

**Not here.** The reader's weights and the journal databases.
