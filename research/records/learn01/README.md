# LEARN01: can the graph learn a missing rule from a checked answer?

**Verdict as recorded: partial.** Run on 24 December 2026.

**Question.** One rule for combining two family relations is removed from the application. The graph asks a donor story, stores the checked answer as a rule, and later stories need that rule. Do their answers become right?

**Result in plain words.** 50 of 68 decisions that needed a removed rule became right (73.5 %). The line fixed beforehand was 75 %. Three of four rules were learned. For the fourth the graph asked the wrong question and stored another rule, which is not true in general. The way the graph chose its question was not better than a simple frequency rule (30 of 71 against 37, p = 0.43). A plain table made the same decision everywhere. Storage, restart and withdrawal were exact.

**Simulated.** The checker is perfect and answers from the generator's own family tree. Stories are synthetic. The reader is the real ERGT kinship reader (NT3, `ergt_identity`, seed 21101), and its weights did not change.

**Limits.** One reader seed, four rules, enriched donors. "0 lost, 0 newly wrong of 448" is weak evidence of safety, because a new rule can hardly remove a right answer in this solver. No other reader was tested.

## Files
- [PREREG.md](PREREG.md), the plan. [FROZEN.json](FROZEN.json) holds the hashes, taken at 2026-12-24T21:01:15Z before any reading.
- [RESULTS.md](RESULTS.md), the result note. [results/score-main.txt](results/score-main.txt) and [results/score-old-stories.txt](results/score-old-stories.txt), the scorer's output.
- [results/summary-main.json](results/summary-main.json) and [results/summary-old-stories.json](results/summary-old-stories.json), reduced from the full score files. The full files name people from the stories and are not here.
- The aliased rows are in [`research/data/learn01`](../../data/README.md) under CC BY-NC 4.0: stories without text, readings, true links and all 17,235 stored decisions of both panels. `python research/data/check_data.py --numbers` computes the 50 of 68, the counts for each rule, the 30 of 71 against 37 and the old-story numbers from them.
- `prepare.py`, `read.py`, `run.py`, `score.py`, `score_legacy.py`, `common.py`, `warm_*.py`, `tests/`: the code that ran. `score_legacy.py` was written after the main result.

## Rerun
Not possible from this folder alone. It needs the ERGT engine, its NT3 checkpoint, the study's data (CC BY-NC 4.0) and the application module `core.orchestration.composition`, which is not on the public main branch yet. `<PYTHON>`, `<NT3_HOME>` and `<WORK>` stand for local paths.
