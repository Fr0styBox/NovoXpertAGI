# Persistent ERGT | Pilot v2 mechanism experiments (local)

These are follow-up experiments to the first pilot (v1). They test the five proposed mechanisms plus a fair timing comparison.

## Scope and conditions

- **Model:** frozen ERGT A3 checkpoint, seed 21101. CPU FP32, one thread. No training.
- **Data:** dev_short and dev_long only. Rows outside the v1 panel are used for every mechanism test.
- **Code:** the v1 candidate package with its opt-in hooks is reused. Each experiment rule was fixed before its run.
- **Compute:** about 533 s in total across all v2 runs.
- **Failed attempt, kept in the record:** one timing attempt failed because parallel processes shared a scratch folder. Only the full-path peak runs completed in it. Those peaks are the ones reported here. Everything else was rerun with per-process folders.

## E2-E4 · Edge evolution, backward correction, retraction

**Design.**
- Old region Q is the first chart of a problem. Its input is never changed.
- New region D holds one fact with the same endpoints as Q's first fact. It comes in two mutually exclusive versions: D1 flips the action token, D2 flips the relation token. D1 and D2 are replacements within one lineage.
- Only the Eq. 8 path is active: no Eq. 1 injection and no event import.
- The prior is the ScopedLedger mean, with q = 1. It is applied to 16 cells: 8 worlds × (fact-occurrence pair + header pair), after the last Eq. 8 update.

**Results** (10 problems, 30 active states):

| Check | Result |
| --- | --- |
| Fused value equals (E_Q + E_D)/2 exactly | 30/30 |
| Geometry of the untouched old region changed (mechanism gate) | 30/30 |
| Clean rebuild from current lineages equals the live state | 30/30 |
| Retraction restores the clean old-region state exactly | 10/10 |
| Wrong scope has no effect | 10/10 |
| D1 → D2 replacement equals D2 alone | 10/10 |

**Downstream changes in Q.**
- Mean absolute fused shift: 0.0046.
- Top-K membership changes: 4 to 10 per state.
- Program-mask changes: 0 to 8 per state.
- Cone changes: 0.
- Event world gate change: 0.0. Event presence change: 0.0.
- Admitted events changed: 0 of 30. Decisions changed: 0.

**Reading.** Backward modification of an unchanged region's geometry now works exactly and reversibly. On A3 it does not reach the event gate or the decision. This matches earlier frozen-model evidence that learned edge weights do not drive A3 decisions. Whether the same mechanism changes answers needs a task where edge weights matter, for example the natural-text benchmark.

## E1 · Relational vs token memory

**Design.**
- 6 side-swap groups, 12 history assignments. Each query lacks the facts that differ between the two histories.
- Fixed, untrained relational summary:
  - `m_i = Σ_f w_f [ψ(relation_f) + ψ(action_f) ± ψ(other endpoint_f)] / Σ_f w_f`
  - `w_f` is the mean edge weight of fact f.
- The summary is injected at gain 1/16 at the header row of entity i.

| Arm | Correct out of 12 |
| --- | ---: |
| Empty | 0 |
| Field only, token memory | 0 |
| Field only, relational memory | 0 |
| Wrong scope, token or relational | 0 |
| Event import only | 12 |
| Event import + token field | 12 |
| Event import + relational field | 12 |

**Do the two histories produce different memories?**
- Token memory: 0 of 6 groups.
- Relational memory: 6 of 6 groups.

**Maximum field change.**
- Token memory: 0.011 to 0.017.
- Relational memory: 0.013 to 0.018.

**Reading.**
- The relational summary does carry the distinguishing information. The token summary does not.
- A field residual still cannot create events. A3 events are read from fact tokens. Knowledge transferred only through entity rows of the field never becomes an admitted event.
- In this architecture, durable knowledge has to be stored and transferred as events or relations. That supports the relational-memory hypothesis in its event form, not in its field-injection form.

## E5 · Connected scaling

**Design.**
- Single connected problems with 2 to 6 charts.
- A one-token edit (an action token) to the middle fact, then the edit is reverted.

| Tokens | Hops | Charts | Re-encoded (edit, revert) | Incremental s | Rebuild s | Equal to rebuild | Restored |
| ---: | ---: | ---: | --- | --- | --- | --- | --- |
| 185 | 8 | 2 | 1, 1 | 0.46, 0.43 | 1.64, 1.92 | yes | yes |
| 363 | 16 | 3 | 1, 1 | 1.11, 1.06 | 4.92, 5.02 | yes | yes |
| 363 | 16 | 3 | 2, 2 | 2.00, 2.20 | 4.60, 5.08 | yes | yes |
| 683 | 32 | 6 | 2, 2 | 2.83, 2.03 | 10.36, 9.92 | yes | yes |
| 683 | 32 | 6 | 2, 2 | 2.04, 2.19 | 10.37, 13.36 | yes | yes |

- **Edit cost stays local.** Inside one connected problem, a local edit re-encodes 1 to 2 charts regardless of problem size. The incremental update is 3.5 to 5 times faster than a rebuild at 683 tokens. [Correction: the table above gives 3.7 to 6.1, see README.md.]
- **No dependent chart re-encoded (`prior_updates` = 0).** The cause is the restricted-transport model itself: chart field rows depend only on the token and its position. Dependent charts therefore had unchanged inputs and needed no re-encoding, which is correct.
- **Not tested:** the maximum anchor degree was 2, so high-fan-out anchors remain untested.

## E6 · Fair timing and memory

**Timing design.**
- Same audit work on both paths: no contract-tensor hashing on either.
- The split path still computes two field digests per chart, so its timing is conservative.
- Interleaved, median of 3 CPU runs.

| Tokens | Charts | Largest chart | Full CPU s | Split CPU s | Change | Same graph |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 105 | 2 | 87 | 0.59 | 1.34 | +126% | yes |
| 123 | 2 | 96 | 0.63 | 1.55 | +148% | yes |
| 159 | 2 | 123 | 1.00 | 1.48 | +48% | yes |
| 185 | 2 | 122 | 1.52 | 1.72 | +13% | yes |
| 221 | 2 | 140 | 2.25 | 2.34 | +4% | yes |
| 363 | 3 | 165 | 6.03 | 5.06 | −16% | yes |
| 683 | 6 | 197 | 18.38 | 11.64 | −37% | yes |
| 683 | 6 | 197 | 16.86 | 10.98 | −35% | yes |

**Peak working set, each path in its own process:**

| Tokens | Full MiB | Split MiB |
| ---: | ---: | ---: |
| 123 | 240 | 233 |
| 363 | 406 | 256 |
| 683 | 785 | 276 |

**Reading.**
- The CPU crossover lies between about 220 and 360 tokens on this machine.
- Split peak memory stays nearly flat with length, while full-path memory grows quadratically.
- All 8 split graphs were identical to the full graph.
- A length-based routing rule can be set provisionally: one field below about 250 tokens, several above. One machine and one checkpoint are not enough to fix the threshold.

**Deviation from the stated rule.** Two 683-token charts reached 197 tokens, above the 192 target. The header-keyed rule does not guarantee the cap.

## Overall

| Claim | Status |
| --- | --- |
| Regional reading reproduces the intact event graph | Held on 8/8 timing rows and 6/6 v1 rows |
| Regional reading reduces memory and long-input time | Held at 363 and 683 tokens |
| Exact, reversible incremental maintenance (including Eq. 8 backward modification of an unchanged region) | Demonstrated |
| Durable knowledge transfer | Works through events, 12/12. Does not work through field injection, 0/12, token or relational |
| Decision-level learning from evolving edge weights | Not shown on A3, by design of the task. Needs a benchmark where edge weights matter |

Not tested:
- Training of any memory map.
- Continual learning with weight updates.
- More than one seed.
- High-fan-out anchors.
- Uncertain identity across documents.
