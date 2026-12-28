# Brain 01.1: remembered experience inside the geometry

**Verdicts as recorded.** T1 identity: **pass**. T2 utility gate: **fail**. T3 comparison of arms: **inconclusive for E**. T4 error amplification: **pass**. T5 withdrawal and restart: **pass**. Added arm F: **contradicted**. Added arm G: **graph suffices**. Run on 27 December 2026.

**Question.** Can a checked experience, stored as a small change of one edge weight, repair later readings?

**Result in plain words.** The memory loop works as software. The feedback did not help: it repaired 0 bindings and harmed 0. The changed weight moves a score and not the chosen endpoint. Rereading at a place where the graph contradicts itself (arm G) did change readings, but simply deleting the flagged relations had the better net count, so geometry was not shown to be necessary. The best result is the flag itself: a missing or incompatible inverse marks a reading error with 75 % precision and 65 % recall.

**Simulated.** Synthetic stories, a perfect checker. The active tickets and donor weights of T4 and T5 were invented, in a scratch scope. The real gate never opened.

**Limits.** One reader seed, few sealed cases, chosen on a difficult pattern. F was close to a null test.

## Files
- [NOTE.md](NOTE.md), the result note. [results/metrics.json](results/metrics.json), the numbers.
- [PLAN-11.md](PLAN-11.md), [NEXT-RULE.md](NEXT-RULE.md) (arm F) and [ARM-G.md](ARM-G.md), byte for byte as frozen. Hashes in `run/FROZEN-E.json` and `run/F-FROZEN.json`. [PLAN.md](PLAN.md) is the parent plan with local paths replaced.
- `run/`: the code and stage results. `review/`: the recount by a second agent. `probe/`: three probes made before the plan. `receipts/`: interface notes and test logs.
- `kit/` and `kit11/`: a small, independent formulation of the guard rules with its tests.

## Rerun
From `kit11/`: `python -B run_checks.py` runs 39 synthetic checks offline with the standard library. The study itself needs the ERGT engine at `f80be39`, its checkpoint and local story data.
