# AI Review 01

**Verdict as recorded:** the frozen ERGT reader does not use the branch when it decides what a condition means.

**Question.** Does the reader know whether an update sits in the `then` or the `else` part?

**Result.** On a balanced set of 24 cases each seed answered 8, got 4 right and completed 0 of 6 quartets. Every answer followed the operator alone. The training data had no `else` at all. In a synthetic curriculum ERGT ties a trivial word-window control. In an exploratory probe the frozen state does carry the branch at familiar distances (191 of 192) but not at longer ones (30 of 48, near chance). The condition for crediting ERGT edges was not met.

Right answers in the synthetic curriculum, of 48 in each column:

| Arm | Development | Longer paths | Side branches | Reversed syntax |
|---|---:|---:|---:|---:|
| Frozen ERGT, small head | 48 | 48 | 48 | 0 |
| Word-window control | 48 | 48 | 48 | 0 |
| Word-window control without names | 48 | 48 | 48 | 0 |
| ERGT, edges permuted, head refitted | 48 | 48 | 48 | 0 |
| ERGT, edges permuted, head not refitted | 0 | 0 | 41 | 0 |
| Untrained ERGT | 36 | 12 | 24 | 0 |

The head does react to the edges it was fitted on, but after refitting nothing is lost without them.

**Simulated.** Original synthetic code, given endpoints in the probe. **Limits.** The probe was added after the first result, with rules fixed before it ran.

**Removed.** The sections of the note and the fields of the metrics about reviewing corpus functions and control items for a human audit.

**Files.** [PREREGISTRATION.md](PREREGISTRATION.md), [PROBE-PREREG.md](PROBE-PREREG.md), [NOTE.md](NOTE.md), [metrics.json](metrics.json), `contrast_run.py`, `probe.py`, `bridge_head.py`. In `results/`: `contrast-rows.jsonl` has the 24 cases with operator, branch, reference and both answers, `curriculum-rows.jsonl` the 192 curriculum cases with the answer of every arm, and `probe.json` the totals of the probe. **Check.** `python -B ../recount.py --check` recomputes the numbers of this page from the rows.

**Not here.** The code strings and texts of the cases and the scripts that made them, which come from a task kit, and everything about the human audit. **Rerun.** Not possible from here: it needs the checkpoints.
