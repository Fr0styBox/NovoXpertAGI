# Persistent ERGT | A3 development pilot

The controls passed on the measured subset.

One frozen checkpoint. 1 CPU thread. No training. No equivalence or scaling claim.

| Worker | Status | Wall seconds | Peak working set MiB |
|---|---|---:|---:|
| baseline | finished | 29.86 | 859.91015625 |
| candidate | finished | 84.641 | 271.13671875 |

| Question | Result |
|---|---|
| T1 Masked recall and field feedback | no_demonstrated_field_gain |
| T2 Incremental vs clean rebuild | matched_sample |
| T3 Partitioned vs intact A3 | no_loss_on_sample |
| T4 Revision and restoration | unproven |
| T5 Growth screen | observations_only |

Two history assignments. Correct with memory 2/2, zero gain 2/2, empty 0/2, swapped 0/2.

| Case | Hops | Gold | Original | Split | Same costs | Same graph |
|---|---:|---|---|---|---|---|
| base | 4 | B | B | B | True | True |
| insert | 4 | A | A | A | True | True |
| swap | 4 | A | A | A | True | True |
| unsupported | 4 | abstain | abstain | abstain | True | True |
| eight | 8 | B | B | B | True | True |
| long32 | 32 | A | A | A | True | True |

History and revision decisions ['B', 'A', 'B', 'A', 'B'] against ['B', 'A', 'B', 'A', 'B'].
Losses vs original at transition indices [].
Measured independent edge fusions 0. Zero leaves the Eq. 8 prior effect untested.

| Episodes | Median wall ms | Median CPU ms | Initial payload bytes |
|---:|---:|---:|---:|
| 2 | 1205.8237 | 1203.125 | 59299 |
| 5 | 1266.2692 | 1250.0 | 169154 |
| 11 | 1713.159 | 1718.75 | 409516 |

## Coverage limits

T2 and T4 reuse the same edit stream. T5 replays fixed edits on small stores. These are correlated observations.
The 16-hop panel and broad generalization are outside this short run. A missing long row leaves long-range ability unresolved.
Timing includes cache lookup and solve, with separate audit hashes. Per-process peaks include the runtime.
The candidate uses a fixed residual, without a trained memory map. No witness-path, order-independence or universal locality claim follows.
Read metrics.json for skipped, failed and interrupted work. Verify adapter semantics locally before sharing.
