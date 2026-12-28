# Branch Reader 02

**Verdict as recorded: undertrained, no conclusion.**

**Question.** With the shortcuts of [Branch Reader 01](../branch-reader-01/README.md) removed, does the encoder read the branch at unseen distances and in unseen structures, and do induced edges beat token order?

**Result.** One fit reached 110 of 128 near rows (85.9 %). The registered line was 90 %, so the run stopped and no control was trained. There is no comparison of edges with order. Afterwards a flaw of the design was found: in training, a long gap mostly meant "no effect", which may explain the far rows (29.7 %).

**Simulated.** All code is generated. Endpoints are given. **Limits.** One seed, one arm.

## Files
- [PLAN.md](PLAN.md) and [AMENDMENT-2.md](AMENDMENT-2.md), byte for byte as frozen, hashes in `FROZEN.sha256`. [AMENDMENT-1.md](AMENDMENT-1.md), [AMENDMENT-3.md](AMENDMENT-3.md), [RESULTS.md](RESULTS.md).
- `gates*.json` and `gen_branch2.v1.txt`, `.v2.txt`: the gate runs that led to changes before training.
- `eval/`: inputs and answer keys, **closed**. `runs/`: predictions and log. `verify02/`: an independent scorer and shortcut search.

## Rerun
`python -B score2.py` recomputes `results.json` from predictions and keys, offline. It gave the same content when these records were prepared. Training needs PyTorch and the ERGT engine.
