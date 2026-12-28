# Engine optimization: the same answer in less time

**Verdict as recorded: one method adopted, the frontier closure for A3.** Outputs were equal bit by bit on 77 of 77 problems. Pair-distance tiling: **not adopted**. Measured on 24 December 2026.

**Question.** Which speed ideas from the research code return exactly the same output as the engine that the application used, and do they save time?

**Result in plain words.** On long inputs (363 and 719 tokens) the model's time fell by 34 to 41 %. A whole request took 16 to 21 % less time, with overlapping ranges. Inputs of 123 and 159 tokens show no reliable gain. Peak memory did not change. Kinship stories do not use this closure and gain nothing. Tiling gave equal outputs without a reliable gain.

**Simulated.** Nothing. These are timings of a real program, on one Windows server with two CPU threads that also ran other services.

**Limits.** One served checkpoint, one problem per length, five rounds. Equality on 77 problems is strong evidence and not a proof for every input. The gate ran at two threads only.

Ideas tried before this study, most of them not adopted, are in [EARLIER-PILOTS.md](EARLIER-PILOTS.md).

## Files
- [REPORT.md](REPORT.md) and [COMPARISON.md](COMPARISON.md), the two reports. Lines about repository housekeeping were removed. Engine commits named there belong to the ERGT repository.
- [results/benchmark/](results/benchmark/) and [results/equality/](results/equality/): timing and equality records. `tolerance.json` holds the rule fixed before the run: zero tolerance. `FROZEN.json` holds the hashes of the panel and the rule.
- `benchmark.py`, `equality.py`, `measure.py`, `dump.py`, `check_worker.py`, `fallback.py`, `research_side.py`, `worker_tools.py`, `common.py`: the measuring code.

The arm called `study` runs the core of the original ERGT study. Its loader (`study_side.py`) is not here. A list of 148 audited components is also left out, because it is about private repository contents.

## Rerun
Not possible from this folder alone. It needs the ERGT engine at the named commits and its checkpoints.
