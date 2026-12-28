# Seed 02 deviations (PROTOCOL.md itself is unchanged)

1. 2026-12-23T21:17Z: the host session reset killed fit A2/22201 before it wrote a log or checkpoint. Its empty folder is kept as `runs/interrupted-A2-22201`. The fit restarts from update 0 with the same seed, code and data. No prediction or score had been made. A1/22201 had already completed and is kept.
2. `run_resume.sh` replaces `run_all.sh`: same commands, order and limits, but completed runs are skipped.
3. A1/22201 ran while six agents used the CPU (572 s for 320 updates, near the 600 s cap). The cap is wall time, so CPU load can cut a run short. Compare `updates` across arms before comparing scores.

## Unequal update count (recorded before any score existed)

- A3 / 22201 reached the 600 s time cap after 314 of 320 updates (601.8 s). A1 and A2 with the same seed completed 320.
- Other work was running on the same machine during this fit, so CPU load is a possible cause. It was not measured.
- The fit is kept as is. Any A3 comparison at seed 22201 must state the 314 versus 320 updates.

## Completion of fits cut by wall time (rule fixed before any score existed)

- The owner asked for the short fit to be completed. No optimizer state was saved, so it cannot be continued. It is repeated from update 1 by `work/train2_full.py`: same frozen code, data, seed and 320-update limit, with the wall cap raised from 600 s to 3000 s.
- The rule applies to every fit whose status is `time_limit`, in any arm. Fits that reached 320 updates are not repeated.
- `scores.json` stays the result under the original protocol. `scores-complete.json` holds all six runs at 320 updates and is used for comparisons between arms. Both are reported, whichever looks better.
- The loss trace of a repeated fit is compared with the original over their common updates, to show whether it is the same run.
- A1 / 22202 also stopped on wall time, at 236 of 320 updates (601.7 s). It falls under the same rule and will be repeated in full. Still no score exists.

## Interpretation note (added after the first scores)

- The evaluation has no chain-length axis and needs no multi-step composition. Equal scores for A1, A2 and A3 therefore cannot support or reject the long-chain claims of ERGT. The protocol, data, screens and scores are unchanged.

## Outcome of the repeated fits (2026-12-23T23:13Z)

- A3/22201 and A1/22202 completed 320 updates. Recorded losses are identical to the originals over the common 314 and 236 updates, and undisturbed predictions are identical on all 120 rows.
- `scores-complete.json`: all six runs 84/120, same as `scores.json`. Edge effect 0 and 0, "inconclusive". The only changed score is the A1/22202 edge permutation: 5 exact rows lost instead of 2.
