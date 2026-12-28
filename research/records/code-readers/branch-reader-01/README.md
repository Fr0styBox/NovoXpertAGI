# Branch Reader 01

**Verdict as recorded.** The registered rules fire in both seeds: edges contribute across distance (64.6 and 50.5 points), and induced geometry contributes beyond token order (29.5 and 13.3). **But** absolute position leaks and every arm fails decoys. Its own successor calls the verdict provisional.

**Question.** Trained on original synthetic Python, does an ERGT encoder learn the joint effect of operator, negation and branch, keep it at unseen distances, and do its edges matter?

**Result.** Far rows: 87.8 and 81.0 % with induced edges, 58.3 and 67.7 % with an order-only control, 23.2 and 30.5 % without edges. One extra line before the `if` drops the edge model on near rows from 48 of 48 to 24 and 6 of 48 (two seeds). On decoy rows no arm gets more than 12 of 96. A later check found that the token gap modulo 6 predicts the label perfectly on near, far and decoy rows ([gap01](gap01/gap01.json)). "Scope" is therefore not supported.

**Simulated.** All code is generated. Endpoints are given. **Limits.** One template, two seeds. The order-only arm ran after the other arms were known, by [Amendment 2](AMENDMENT-2.md). Compute was about 58 minutes, over the 40 planned.

## Files
- [PLAN.md](PLAN.md) (three internal references removed), [AMENDMENT-1.md](AMENDMENT-1.md), [AMENDMENT-2.md](AMENDMENT-2.md), `FROZEN.sha256`, [RESULTS.md](RESULTS.md), `NOTES.txt` (deviations with times).
- `results.json` was written before the order-only arm ran. `RESULTS.md` supersedes it.
- `eval/`: inputs and answer keys, **closed**. `runs/`: predictions and training logs. `knock01/`, `gap01/`, `verify01/`, `verify02/`: later checks.

## Rerun
`python -B score_branch.py` recomputes all metrics from predictions and keys, offline. It overwrites `results.json`, now with the order-only arm. `python -B verify01/verify.py E-22301 D-22301` is a second scorer. Training needs PyTorch and the ERGT engine.
