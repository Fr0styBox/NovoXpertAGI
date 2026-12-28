# AI Review 01

**Verdict as recorded:** the frozen ERGT reader does not use the branch when it decides what a condition means.

**Question.** Does the reader know whether an update sits in the `then` or the `else` part?

**Result.** On a balanced set of 24 cases each seed answered 8, got 4 right and completed 0 of 6 quartets. Every answer followed the operator alone. The training data had no `else` at all. In a synthetic curriculum ERGT ties a trivial word-window control. In an exploratory probe the frozen state does carry the branch at familiar distances (191 of 192) but not at longer ones (30 of 48, near chance). The condition for crediting ERGT edges was not met.

**Simulated.** Original synthetic code, given endpoints in the probe. **Limits.** The probe was added after the first result, with rules fixed before it ran.

**Removed.** The sections of the note and the fields of the metrics about reviewing corpus functions and control items for a human audit.

**Files.** [PREREGISTRATION.md](PREREGISTRATION.md), [PROBE-PREREG.md](PROBE-PREREG.md), [NOTE.md](NOTE.md), [metrics.json](metrics.json), `contrast_run.py`, `probe.py`, `bridge_head.py`. **Rerun.** Not possible from here: it needs the checkpoints.
