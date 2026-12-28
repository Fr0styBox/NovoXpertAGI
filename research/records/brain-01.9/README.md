# Brain 01.9: does choosing the third question help?

**Verdict as recorded: no gain shown.** By its own plan the comparison is also **uninformative**, which is not the same as "no effect". A third question was allowed in only 2 of 17 mixed histories, in 2 of 11 pairs, and an interval above zero needs at least 4 positive pairs. Nothing is promoted, and the deployment gate is **blocked**. Run on 28 December 2026.

**Question.** A lesson holds one right and one wrong rule. Two questions have been asked. If a third is allowed, is a targeted choice (F3) better than a uniform draw from the same eligible questions (UNI)?

**Result in plain words.**
- **The primary comparison is zero in all 11 pairs.** In 15 of 17 mixed histories no third question was allowed. In the other two, F3 and UNI chose differently, but every eligible question led to the same rules.
- **Repair helps while replies are true.** Against a lesson that is never checked, wrong answers on mixed lessons fall from 116 to 20, and utility rises by 0.154 [0.064, 0.259]. Arm W reaches the same or more without a third question.
- **One shared wrong checker turns repair into harm.** On clean lessons utility falls by 0.399 [-0.474, -0.326]. In a simulated row where two independent checkers must agree, that harm practically disappears.
- **Keeping an unrefuted rule (E+)** wins with one wrong rule and loses with two. This repeats 01.8 on new stories.
- **The stored lesson was safe.** In 108 jobs with a false checker it was held 77 times and overwritten 0 times. The price is fewer answers.

These contrasts are secondary and not corrected for multiple comparisons.

**Simulated.** All replies, all checker errors and the second checker. Synthetic families. Mixed lessons were built on purpose, so their rate says nothing about how often they occur: the unselected stream produced none.

**Limits.** 11 of 12 planned pairs exist. Only one real origin of verification exists, so a durable change could not be tested. Development had already shown few third questions, and a power check at that point was missing.

## Files
- [NOTE.md](NOTE.md), as delivered. It names `records/`, `data/` and `code/` of the original package. Here the plan files stand beside the note, results are in `results/`, and code is in `run/`, `export/` and `review/`.
- [PLAN-19.md](PLAN-19.md), byte for byte as frozen, with [DRAFT-19.md](DRAFT-19.md), [CRITIQUE-19.md](CRITIQUE-19.md) and [DEV-LOG.md](DEV-LOG.md). `run/FROZEN.json` was written at 11:37:08. `run/FROZEN-CHECK.json`, at 13:33:32, compared 33 files and found 0 changed.
- [CORRECTIONS-19.md](CORRECTIONS-19.md): everything that changed after the freeze, with time and what was visible.
- [results/decision.json](results/decision.json): the frozen rule applied. It prints "no gain shown" without the qualifier above and is kept as produced.
- `results/metrics.json` and `results/store-checks.json` are **reduced**: values by pair and by case are removed, numbers in the first are rounded to six decimals, and the secondary readers keep only truthful replies and one false world.
- [review/RECOUNT.md](review/RECOUNT.md): recount by an agent without our metrics code. It is a check and not an independent replication.
- `LEDGER.jsonl` and `USAGE.jsonl`: every start and stop, with time, CPU and memory.

## Rerun
Not possible from this folder alone. `export/replay.py` recomputes the decision chain without a model, but needs the row files listed in [DATA.md](../DATA.md). It also needs the folder layout of the original package.
