# Brain 01.6: one question about a wrong lesson

**Verdicts as recorded.** C1, a question about the rule against no check: **supported by the registered rule** (3 of 4 twin pairs gain, one unchanged, none loses). C2, which bank yields a usable question: **not supported in either direction**. C3, fact first or rule first: **untested on fresh stories**. Run on 28 December 2026.

**Question.** Two receipts follow one false story world, so a wrong rule passes the gate. Can one question on another family stop the damage?

**Result in plain words.** Under stress, right minus wrong is 22 without a check, 61 with the question and 86 if the lesson had never been learned. No right answer was lost on clean lessons with truthful replies. A YES vouches only for the rule that the question could expose. A NO must be stored, or the next gate pass admits the same rule again, 16 of 16 times. Simply keeping the old answer is a strong free rival (70).

**Simulated.** All replies come from the reference. False lessons were constructed, and siblings were chosen so that damage is possible. The direction of C1 is therefore largely built in. What was measured is coverage.

**Limits.** Four pairs, so no p-values. Three wrong lessons got no question and two got a YES.

## Files
- [NOTE.md](NOTE.md), [results/metrics.json](results/metrics.json) as first run, and [results/metrics-corrected.json](results/metrics-corrected.json). The recount found a bug in the old-story part only: the correct total is 796 rows, not 812. `corrected/difference.json` compares the runs.
- [PLAN-16.md](PLAN-16.md) and [AMENDMENT-1.md](AMENDMENT-1.md), byte for byte as frozen. The amendment replaced a search that hit its time limit. Hashes in `run/FROZEN.json` and `AMENDMENT-1.sha256`.
- `run/`: the code. `fixed16.py`: the corrected run. [review/recount.md](review/recount.md): the recount and its objections to the first wording. `kit/`: routing rules with tests.

## Rerun
From `kit/`: `python -B test_routing.py` runs offline. The panel needs the ERGT engine, its checkpoint, the store candidate and local story data.
