# XR Head 01 preregistration (written before any fit)
Module: the XR code reader (CodeReader2), diverse identity A1 checkpoints, seeds 22201 and 22202, never merged. Eval mode, batches of 4 in file order, deterministic aliases.
Frozen: token states h (output of the reader's LayerNorm `norm`, before slot addition), edges, slots, pointers, span head, candidate generator, per-relation max over (token, slot), NULL = 0, checkpoint.
Pooling: x, y = arithmetic mean of h over the tokens of the source and target span.
Examples: the 384 diverse training rows, links condition->insert and condition->append (768; 16 form x branch x target bins of 48). Annotated endpoints are used only for the training loss and a separate oracle probe.
Arms: F original; T refit of the two type-output rows and biases only (all other parts fixed, full recomputed max, Adam 0.01, 320 full-batch updates, logits u-v, start at original values); A and J the kit heads (width 32, 320 updates, Adam 0.01). Binary cross-entropy; not comparable with the earlier full relation loss.
Decode: guard-only, peak preserving (u'=p+min(0,d), v'=p-max(0,d)) on every ordered pair of predicted spans; original tie policy; T unconstrained logged separately.
Scoring: panel predictions are saved before panel answers are read; 24 familiar rows with the XR-Control evaluator, split into 18 rows overlapping training after abstraction and 6 others. Training graphs with score3.
Target: 768/768 per seed; 6/6 quartets per seed. A product bridge is attempted only if J meets both in both seeds.
Limits: 60 min total, computation stops at 55; one serial worker, 2 threads; watchdog and ledger of review 01 (ledger is append only, stage head01). No second round.
