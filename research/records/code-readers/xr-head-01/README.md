# XR Head 01

**Verdict as recorded:** a small endpoint-conditioned readout fits the effect that the original head missed. It does not yet give a usable product binding.

**Question.** Is the effect present in the frozen states of the reader?

**Result.** The joint readout J fits 768 of 768 training links and gets 24 of 24 panel rows in both seeds. The original head gets 12. An additive readout does almost as well, so there is no evidence that mixing is necessary. Admission still returned `unresolved`: usable bindings 0.

**Limits.** Familiar forms only. 18 of the 24 panel rows equal a training row after abstraction. ERGT states were not compared with other features.

**Simulated.** All code is synthetic. **Files.** [PREREGISTRATION.md](PREREGISTRATION.md) (before any fit), [NOTE.md](NOTE.md), [metrics.json](metrics.json), `run.py`, `bridge.py`. **Rerun.** Not possible from here: it needs the frozen checkpoints and the task kit.
