# NovoXpertAGI • Seed 01 return

## Decision

**A real ERGT code reader was built, trained within budget and connected to the V3 ReaderPort. It failed the fit screen, did not transfer and showed no edge benefit.** These are the strongest supported results. Training memorised most of its 12 rows. On 24 held-out rows no graph was exact, and permuting the edges changed no outcome. Next action: inspect the two failure modes below and design varied training examples. Run no scale-up and no rerun on these held-out rows.

Separate claims:
- **Working adapter: yes.** A live reading from the trained reader reached a disposable V3 sidecar.
- **Trained model: yes**, diagnostic only.
- **Admitted event:** proposed observations only, never promoted.
- **Verified transfer: no.**

## Evidence

**Reader.**
- **Substrate:** the locked NT3 geometric substrate with the identity transport kernel (the `ergt_identity` arm): 8 directed worlds, 3 passes, width 64. Fresh weights and a training-only vocabulary of 35 symbols. Each occurrence keeps its own spelling-derived identity code.
- **Heads:** a span head (first, last and mean states plus length) and two relation slots per token with a ±3-token window. Pointers over all candidate spans consume the per-world means of the directed edge weights in both directions.
- **Size and loss:** 187,684 trainable parameters. Loss is span CE plus pair CE plus 0.1 × the NT3 geometry regulariser.
- **Training:** one attempt, seed 21101, 128 updates on 12 rows, 77.6 s of training.
- **Proposal coverage:** 36/36. The inputs were the code strings only.

**Gradient and health checks.**
- Before the first update, the pair loss alone reached:
  - the edge tensor (norm 7.5e-3);
  - the pointer weights (1.13);
  - the world-weight parameter `world_log_scale` (2.3e-4).
- With the edges detached, that parameter's gradient is exactly 0. The geometry signal therefore flows only through the directed edges.
- Masking: padding changes logits by at most 2.4e-7.
- Supervised loss: mean of the first 8 steps 5.34, steps 25–32 0.43, last 8 steps 0.014. The step-32 check passed.
- The restored run is identical to the intact run.

| Split · arm | Assigned | Exact graphs | Direction errors | All six correct | Wrong accepted | Behavioural abstentions | Coverage |
|---|---|---|---|---|---|---|---|
| Trained · intact | 12 | 8 | 0 | 8 | 0 | 4 | 12/12 |
| Renamed · intact | 12 | 0 | 0 | 0 | 0 | 12 | 12/12 |
| Contrast · intact | 12 | 0 | 0 | 0 | 0 | 12 | 12/12 |
| Trained · disturbed | 12 | 8 | 0 | 8 | 0 | 4 | 12/12 |
| Renamed · disturbed | 12 | 0 | 0 | 0 | 0 | 12 | 12/12 |
| Contrast · disturbed | 12 | 0 | 0 | 0 | 0 | 12 | 12/12 |
| Any split · restored | identical to intact | | | | | | |

**Weakest predicates.**
- On renamed rows, `provides` and `emitted_by` are 0/12.
- On contrast rows, `provides` and `emitted_by` are 0/12, `component_1` 0/4 and `stored_by` 6/12.
- **Renamed versus changed control flow:** both lose the record role. Contrast rows also lose storage and the second key component under the early-continue form and the reversed field order.

**Edge intervention.**
- No held-out row was exact under either arm: 0 intact-only and 0 disturbed-only.
- Pair scores moved by up to 0.27 under permutation. Span scores did not move, because under identity transport the span head reads states that do not depend on the edges.

**Failure 1: two-field keys.** On all four two-field training rows the reader marks the first field access inside the key tuple as an extra key span. The evaluator then refuses the route. This is the whole training shortfall.

**Failure 2: unseen names.** On every held-out row the loop's record variable is a name outside the training vocabulary, and no record span is predicted. Every link from the record is lost, so the evaluator abstains on all 24 rows. It accepted no wrong answer.

**V3 path.**
- The trained reader ran as a private subprocess behind the unchanged adapter and returned a proposed reading for a trained snippet.
- From that graph the core chose the two invented records that separate an ID-only key from an issuer-scoped key: same ID, different issuer. ID-only keeps one record and issuer-scoped keeps two. The reading says ID-only.
- On a renamed snippet it abstained, because the route was incomplete.
- Each of these returned its own failure status, with no fixture fallback:
  - a rejected model version;
  - a timeout;
  - a missing worker;
  - malformed output;
  - an unsupported task;
  - an unconfigured real mode.
- The sidecar held 7 proposed observations:
  - a duplicate import was a no-op;
  - a restart left the state unchanged;
  - the wrong scope saw nothing;
  - withdrawal restored the empty state exactly;
  - a replay after withdrawal was refused.
- All records were invented and labelled. A trained-row reading shows plumbing, not learning.

**Cost.**
- Training: 77.6 s wall and 153.5 s CPU. The whole training process took 93 s.
- Prediction of three arms: 34 s per process, about 4.3 s per arm.
- Peak memory: 654 MiB process working set and 618 MiB sampled process-tree sum. Sampled every 200 ms, with one gap above 400 ms; shared pages may be double-counted.
- Failed attempts: 0. Resource stops: 0.
- One inbound file. 0 model calls, 0 uploads.

**Rights.** The shard is CC BY 4.0 metadata. The rights for code, training and redistribution are not yet reviewed, and that review stays open.

## Retained locally

These stay in the private job area:
- the kit copy, protocol, command log, panel, private patch, reader code, worker and checkpoint with its digest;
- the training and monitor logs;
- the three prediction files with logits, the scores, the paired comparison, the V3 path log;
- the shard and the pending audit files.

They are enough to reproduce the run. The original private source, its checkpoints, both migration branches, the main branch, the editor, the user stores and all external services were left untouched. Nothing was pushed, merged, published or uploaded.
