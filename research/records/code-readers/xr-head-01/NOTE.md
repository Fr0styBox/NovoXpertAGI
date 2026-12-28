# XR Head 01

**Result.** On the frozen states, a small endpoint-conditioned readout fits the control effect that the original head missed. It does not yet give a usable product binding.

| Arm | Training links, 22201 / 22202 | Panel rows correct (of 24) | Full quartets (of 6) |
|---|---|---|---|
| F, original | 384 / 384 of 768 | 12 / 12 | 0 / 0 |
| T, original output rows refitted | 436 / 464 | 12 / 7 | 0 / 0 |
| A, additive residual | 768 / 768 | 23 / 23 | 5 / 5 |
| J, joint residual | 768 / 768 | 24 / 24 | 6 / 6 |

**Reading of the table.** Endpoint conditioning helps. There is no evidence that mixing before the nonlinearity is necessary: A also fits all training links, and A and J differ by one panel row per seed. T failing does not prove the original head cannot express the contrast; its loss was still falling slowly at update 320.

**Limits.** Familiar forms only. 18 of the 24 panel rows equal a training row after abstraction; J and F on the other six score 6/6 and 3/6 in each seed. ERGT states were not compared with any other features. Training graphs under J are exact for 384/384 and 325/384 rows; the 59 misses in seed 22202 are older non-effect errors.

**W1 bridge (attempted).** With J the predicted effect is correct on W1 and its opposite branch in both seeds (original reader: one of the two per seed), and agrees with execution. Admission still returns `unresolved`, so no eligible action changes and usable bindings are 0. The cause seen here: the loop position span is predicted but linked to nothing, and the private worker reports it as left open. No rule was loosened.

**Decision.** Keep J private and undeployed, and end this series. The reader milestone stays open. Continue the world-model and lesson work with the parser as the credited baseline. Whether an unused position span should count as open is a separate owner decision.

Elapsed 833 s of 3600 s, one worker, two threads, no GPU or network. Jobs are recorded in the existing ledger.
