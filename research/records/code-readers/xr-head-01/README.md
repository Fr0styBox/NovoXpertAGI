# XR Head 01

**Verdict as recorded:** a small endpoint-conditioned readout fits the effect that the original head missed. It does not yet give a usable product binding.

**Question.** Is the effect present in the frozen states of the reader?

**Result.** The joint readout J fits all training links and gets all 24 panel rows in both seeds. The original head gets 12. An additive readout does almost as well, so there is no evidence that mixing is necessary. Admission still returned `unresolved`: usable bindings 0.

| Arm (seed 22201 / 22202) | Training links, of 768 | Panel rows, of 24 | Full quartets, of 6 |
|---|---|---|---|
| F, original | 384 / 384 | 12 / 12 | 0 / 0 |
| T, original output rows refitted | 436 / 464 | 12 / 7 | 0 / 0 |
| A, additive | 768 / 768 | 23 / 23 | 5 / 5 |
| J, joint | 768 / 768 | 24 / 24 | 6 / 6 |

**Limits.** Familiar forms only. 18 of the 24 panel rows equal a training row after abstraction. On the other 6 J is right in 6 / 6 and F in 3 / 3. Whole training graphs are exact for 384 / 325 of 384 with J. ERGT states were not compared with other features.

**Simulated.** All code is synthetic. **Files.** [PREREGISTRATION.md](PREREGISTRATION.md) (before any fit), [NOTE.md](NOTE.md), [metrics.json](metrics.json), `run.py`, `bridge.py`. In `results/`: `panel-rows.jsonl` and `training-rows.jsonl` have one row for each case with the reference and the answer of every arm, `fit-*`, `pre-*` and `score-*` the fits and totals, `bridge.json` the admission test and `bridge-first-run.json` its first version, whose label for behaviour was wrong. **Check.** `python -B ../recount.py --check` recomputes the numbers of this page from the rows.

**Not here.** The panel's code strings, which come from a task kit, and the hidden states. One sentence of the kit was removed from the `score-*` files. **Rerun.** Not possible from here: it needs the frozen checkpoints and the task kit.
