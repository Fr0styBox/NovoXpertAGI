# Brain 01.2T: ask where the decision depends on it

**Verdict as recorded: "answer gain at graph cost, no promotion".** The trace arm T beats the suspicion arm H on answers, 12 to 1 at 50 questions per 200 stories (p = 0.003). Run on 27 December 2026.

**Question.** With few yes/no questions, is it better to ask about a relation that looks suspicious (H), or about one on which the answer depends (T)?

**Result in plain words.** T ends with 393 of 400 right answers and H with 382. Without questions it is 371. But T leaves 108 wrong pairs in the graph and H 103, so by the rule written before the run T stays off by default. A free rule that fills in exact inverses, tried after the result, explains much of the gain at the large budget. The value of the trace is order when questions are scarce. Two further arms, S and P, are **unresolved**.

**Simulated.** A perfect checker, synthetic stories.

**Limits.** One reader seed. T sees which question is asked and H does not. About half of the gain is a missing reverse relation and not an error found.

## Files
- [NOTE.md](NOTE.md) and [results/metrics.json](results/metrics.json).
- [PLAN-12.md](PLAN-12.md), byte for byte as frozen, hash in `run/FROZEN.json`.
- `run/`: the code. `run/posthoc.json` holds the free-rule control made after the result. `cached.py`: the look at older readings before the plan. `amend.py`: the changes made during rehearsal.
- `kit/`: the trace and question rules. `review/`: the recount.

## Rerun
From `kit/`: `python -B test_trace.py` runs offline. The panel needs the ERGT engine, its checkpoint and local story data. One test file with story-like sentences was left out.
