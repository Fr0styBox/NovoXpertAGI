# Lesson Transfer 01

**Verdict as recorded: partial.**

**Question.** Can a lesson from a verified failure in workspace A give workspace B a useful check, and be withdrawn again?

**Result.** Yes for the check: B exposed the defect in 2 of 2 pairings, with no false preview and no negative transfer in 18 of 18 decisions. After A withdrew its evidence, B matched a clean state in 6 of 6 cases and refused the old lesson in 6 of 6. The message has 703 bytes and is the same in every value but the evidence digest. No for the lesson itself: it is a template. A's experience decides that it is sent, not what it says.

**Simulated.** Owner approval and authentication. One author wrote both sides.

**Files.** [PREREGISTRATION.md](PREREGISTRATION.md) (before any lesson existed), [NOTE.md](NOTE.md), [metrics.json](metrics.json) and the code. `results/pair1` and `results/pair2` hold the readings of both sides, the message, the decisions and the state after withdrawal. `results/score.json` has the 18 scored decisions.

**Rerun.** `python -B ../rerun.py transfer-01` runs both sides again from the stored readings and compares every value. It needs no model. **Check.** `python -B ../recount.py --check` recomputes the numbers of this page from the rows.

**Not here.** The reader's weights and the journal databases.
