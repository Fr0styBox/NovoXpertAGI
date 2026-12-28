# Brain 01.5: withdrawal by source, and rules that contradict an old answer

**Verdicts as recorded.** A, withdrawal by source: **repaired in an isolated copy of the store, not merged**. B1, unassisted transfer: **shown again**. Trace against forecast: **unresolved**. B2, a rule contradicts an old answer: **ask, else keep**, on natural readings with a right rule and a simulated checker. The same question for rules learned in the panel: **unresolved**. A wrong rule on a right graph: **not solved by fact checks**. Finished on 28 December 2026.

**Result in plain words.** On the stored bytes of 01.4 the old code keeps 16 of 16 learned rules after their source is withdrawn, the repaired code 0 of 16. Transfer gave a net gain of 38 with no new wrong answer. When a rule contradicts an old answer, one check with the old answer as fallback gives 18.5 of 25 right. Always keeping gives 13 and always accepting 11. That rests on few stories: an exact test gives p = 0.063 with a right checker.

**Simulated.** Fact checks, checker errors and the arrival of the restored rules. The 57 constructed cases have planted faults.

**Limits.** Episodes were chosen so that a question can teach. A dishonest register of sources is not detected. The build of natural stories stopped at its time limit, with 452 of 600.

## Files
- [NOTE.md](NOTE.md), [results/](results/) with metrics and score logs.
- [PLAN-15.md](PLAN-15.md), byte for byte as frozen, hash in `run/FROZEN.json`.
- [STORE-DIFF-SUMMARY.md](STORE-DIFF-SUMMARY.md) describes the store repair (base `b4a83ab`, candidate `b3551ea`). The patch itself is not here. It should arrive as a reviewed code change with its tests.
- `run/`: the code, with `lifecycle-old.json` and `lifecycle-new.json` for the withdrawal test. `review/`: the recount. `kit/`: safeguards with tests.

## Rerun
From `kit/`: `python -B test_safeguards.py` runs offline. The panel needs the ERGT engine, its checkpoint, the store candidate and local story data.
