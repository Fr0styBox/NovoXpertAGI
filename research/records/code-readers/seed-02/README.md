# Seed 02

**Verdict as recorded:** all six runs reach 84 of 120. Edge effect 0 and 0: **inconclusive**.

**Question.** Do abstract identifiers and contextual token states remove the name failure of Seed 01, and do the induced edges add anything over a matched reader without them?

**Result.** All 6 runs reach 84 of 120, two seeds for each of three arms, and they agree on every kind of row:

- right: familiar forms 48 of 48, rows of Seed 01 12 of 12, renamed rows of Seed 01 12 of 12, changed order 12 of 12
- wrong: changed control flow 0 of 24, changed order and control flow together 0 of 12

So the name failure of Seed 01 is gone, and no arm reads a changed control flow. Edge effect 0 and 0. In one ERGT run the edges were in use: it loses 21 of its exact rows when they are permuted. The evaluation needs no multi-step composition, so the tie cannot support or reject claims about long chains.

**Simulated.** All code is invented. **Limits.** Two seeds, 120 rows: a screen and not a measured effect. Three fits were interrupted or cut by wall time and repeated under a rule fixed before any score existed.

**Files.** [PROTOCOL.md](PROTOCOL.md) (frozen before any fit) and [DEVIATIONS.md](DEVIATIONS.md), which also holds the outcome. `results/scores.json` has the scores under the original protocol, `results/scores-complete.json` the scores after two cut fits were completed. They differ in one value: the second ERGT run loses 5 exact rows when its edges are permuted, instead of 2.

**Rerun.** Generators, training and scoring are in [shared-code](../shared-code/README.md). They need the ERGT engine. **Check.** `python -B ../recount.py --check` recomputes the numbers of this page from the rows.

**Not here.** The test rows and predictions: part of the panel came with the task kit of Seed 01.
