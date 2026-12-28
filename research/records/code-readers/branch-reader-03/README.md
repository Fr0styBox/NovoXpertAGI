# Branch Reader 03

**Verdict as recorded: not trainable at this budget.** By the stop rule, no further fit of this design.

**Question.** With gap, counts and marker order made uninformative, does the encoder read which branch governs an update?

**Result.** After 700 steps the reader got 66 of 128 near rows (51.6 %), where 90 % was needed. With direct supervision of the edges it got 53 of 128. Both read the condition perfectly and the branch at chance (50 %). Supervision did move the edges, but not the answer.

**Simulated.** All code is generated. Endpoints are given. **Limits.** One seed per fit, and the loss was still falling. This is no evidence that ERGT cannot read scope and says nothing about edges against order. The time ceiling was raised from 58 to 150 minutes during the first fit, before any prediction existed. Both versions are kept.

## Files
- [PROPOSAL.md](PROPOSAL.md) (last paragraph about other plans removed), [PLAN.md](PLAN.md), `PLAN-58min.txt`, `FROZEN.sha256`, `FROZEN-58min.sha256`, [RESULTS.md](RESULTS.md).
- `gates*.json` and `gen_branch3.v*.txt`: gate runs and earlier generators. `checks_br02.json`: checks on the saved model of [Branch Reader 02](../branch-reader-02/README.md).
- `runs/`: predictions and logs. The source record holds no panel files for this study, so there is no answer key here.

## Rerun
The panel must first be generated again with `gen_branch3.py`, which needs PyTorch and the ERGT engine.
