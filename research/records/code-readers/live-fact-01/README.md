# Live Fact 01

**Verdict as recorded:** live graph **pass**, experimental evidence only. Normal product consumer **blocked**, zero gain.

**Question.** Does the lesson of [Induce 01](../induce-01/README.md) survive in a live graph with a budget of questions, and can the normal product use it?

**Result.** Questions were stored before they were asked, restarts recovered them without a second charge, and withdrawal removed the candidate. The product could not use it: the evidence shows which context is missing, but does not prove the fact that the lesson needs. The missing role was right in 8 of 8 runs, counting renamed copies. 8 of 8 restarts recovered the stored question without a second charge, and withdrawal of the decisive answer removed the candidate in 4 of 4. The product abstained in 12 of 12 requests. No fact was made up to pass.

**Simulated.** Synthetic oracle, two scenarios, one author. A simple stepwise rule needs the same 10 checks.

**Files.** [PREREGISTRATION.md](PREREGISTRATION.md) (before evaluation), [NOTE.md](NOTE.md), [metrics.json](metrics.json) and the code. `results/previews.json` was frozen before scoring, and `results/result.json` holds the log, score and controls of every run.

**Rerun.** `python -B ../rerun.py live-fact-01` runs the study again from the stored readings of Induce 01 and compares every value. It needs no model. **Check.** `python -B ../recount.py --check` recomputes the numbers of this page from the rows.

**Not here.** The journal databases and working folders of the runs.
