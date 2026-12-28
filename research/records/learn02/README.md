# LEARN02: finding a missing rule by elimination

**Verdicts as recorded.** Identification: **supported**. Control with permuted answers: **passed**. Edge weights of the ERGT reader: **better** than the same model trained without them (p = 0.029). Against one Transformer reader (`arm_a_s3`): **no difference shown** (p = 0.37). Journal against a plain list: equal. Run on 27 December 2026.

**Question.** The graph lacks one rule and may only ask donors their own question. Does elimination over the checked answers find the rule? Do the induced edges of the reader matter for that?

**Result in plain words.** All four rules were found. 84 of 86 decisions that needed them became right, none was lost and 1 of 560 became wrong. With permuted answers a rule was still admitted in 11.6 % of runs, under the limit of 15 %.

**What it does not show.** ERGT is not shown to be better than Transformers. Two weak seeds of the no-edge model make most of the edge gap, and less stable training is a rival explanation. The graph adds storage, provenance and withdrawal, not accuracy.

**Simulated.** Checker: perfect, from the generator. Stories: synthetic. Exactly one rule was missing, and it was taken from a table that contained it.

## Files
- [PREREG.md](PREREG.md), the plan, byte for byte as frozen on 2026-12-27T15:05:57Z. Its hash is in [FROZEN.json](FROZEN.json). It still opens with the privacy notice of that day. The project has since decided to publish the numbers.
- [RESULTS.md](RESULTS.md), the result note. [results/summary.json](results/summary.json), reduced from the full score file: verdicts, reader comparison, unseen sequences and the rule bank. Per-story decisions are left out there.
- The aliased rows are in [`research/data/learn02`](../../data/README.md) under CC BY-NC 4.0: the readings of 20 checkpoints on 358 stories, every arm with its trace, the decisions before and after each rule, and the rule bank. `python research/data/check_data.py --numbers` computes the 84 of 86, the permuted control, the shares of all 20 checkpoints and the exact p values from them.
- `prepare.py`, `read.py`, `learn.py`, `eliminate.py`, `journal.py`, `score.py`, `common.py`, `tests/`: the code that ran.

## Rerun
Not possible from this folder alone, for the same reasons as [LEARN01](../learn01/README.md). It also needs the comparison checkpoints of the ERGT study.
