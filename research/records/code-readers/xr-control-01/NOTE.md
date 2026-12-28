# XR-CONTROL-01 return

**Demonstrated:** both diverse A1 readers output one constant effect, on the 24-case panel and on all 768 effect links of their own balanced training rows (384 correct, mean cross-entropy above the two-way chance value). This is a failure to fit, seen before any transfer question. Condition spans are correct on 24/24; exact quartets are 0/6 per seed.

**Not found:** an imbalance in the training labels, a missing candidate, or an effect link rejected by NULL. The other positive links fit (2048/2048 and 1989/2048).

**Unresolved:** why the head does not fit. Predicate and branch both reach some slot states (the interaction term is not zero), but it is much smaller than the main effects and no aligned slot has the required four-cell sign pattern. Pair loss was flat by the end of training.

**Next, one step, not executed:** compare the original head with a small joint endpoint-conditioned head on frozen token states. Fit the training links before judging the panel.

**Product:** no usable control binding is demonstrated; the milestone stays open.

Elapsed: 806 s of 1800 s. Missing evidence is listed in the JSON.
