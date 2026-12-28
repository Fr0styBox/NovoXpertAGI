# Seed 02 protocol (frozen before any fit, 2026-12-23T21:00Z)

Authority: the owner's approval of Seed 02 in chat, after the Seed 01 root-cause probe. Exploratory, CPU only, invented data only. No network, teacher material, upload, install, publication, merge or push. NT3 and Seed 01 originals are read-only.

## Question
Seed 01 failed on unseen names. A probe of the frozen Seed 01 checkpoint (`<WORK>\seed01\job\analysis\probe1.txt`) found three things:
- psi is context-free under identity transport: 0 of 4,290 states change when another token is replaced;
- the record span is found only for spellings seen in training;
- E links occurrences of the same identifier, but the span head never reads E.

Seed 02 asks two questions. Do NT3-style identifier abstraction plus contextual span typing remove the name failure? Do the induced edges E add anything over a matched no-edge reader?

## Changes from Seed 01 (all predeclared)
1. **Fixed vocabulary.** The vocabulary is defined by the language: keywords, builtins, 15 container methods, operators and structure tokens. Other identifiers become `<id>` or `<attr>`; strings become `<str>`; numbers become `<num>`. Identity lives only in the 64-bit fibre of an alias symbol. Aliases are random at every training step (as NT3 `person_symbols` did) and fixed by the row id at prediction.
2. **Contextual token state.** Token state h = LayerNorm(psi + local window context (±3) + edge context). The edge context is Σ_j E[w,i,j] psi_j and Σ_j E[w,j,i] psi_j for each world, with the diagonal and padding excluded. The span head, anchors and pointer all read h.
3. **Training data.** 384 invented rows (seed 22101). Spellings come from a syllable pool that excludes every kit spelling, keyword and builtin. Training uses forward field order and the `not in` gate only. Structure varies in 3 initialisations, write order and an optional counter statement.

## Arms (equal budget, 2 seeds each: 22201, 22202)
- **A1:** identity kernel with edges (the NT3 `ergt_identity` analogue).
- **A2:** identity kernel, E replaced by zeros before every head. This is the matched no-edge control: same parameters, same code path.
- **A3:** geometry kernel (neighbour transport) with edges (the NT3 `ergt` analogue).

All arms: hidden 64, field_steps 3, 8 worlds, sparse_top_k 16, max_tokens 128.

## Training
- AdamW at 1e-3, other settings default. Microbatch 4. FP32. 2 intra-op threads and 1 inter-op thread.
- At most 320 updates or 600 s of training per run, whichever comes first.
- Loss: CE_span + CE_pair + 0.1 × the NT3 physics regulariser, with balanced CE.
- No tuning or sweeps. The final state is used.
- Watchdog: 900 s wall clock and 4 GiB per run, below-normal priority.
- Gates:
  - masking difference below 1e-4;
  - finite outputs;
  - for edge arms, the pair loss and the span loss each send a gradient above 0 into `substrate.world_log_scale`;
  - at step 32, the mean supervised loss over steps 25–32 is below the mean over steps 1–8.

## Evaluation (read once, after all six fits)
The predictor sees only code. Each reader runs intact, disturbed (one seeded permutation of E on both axes, seed 22102) and restored.

| Set | Rows | One factor vs training |
|---|---|---|
| dev | 48 | none (in distribution, seed 22102) |
| s01_trained | 12 | kit spellings (Seed 01 fit rows, never trained on here) |
| s01_renamed | 12 | kit spellings (Seed 01 renamed rows) |
| order | 12 | reversed field order |
| flow | 24 | `if k in seen: continue` gate |
| s01_contrast | 12 | reversed order + continue gate (+ spellings) |

## Frozen screens
- Exact graph and, where probes exist, all six probes correct must reach these thresholds:
  - name transfer: at least 9/12 on both s01_trained and s01_renamed;
  - order: at least 9/12;
  - flow: at least 18/24;
  - contrast: at least 9/12;
  - dev: at least 36/48.
- Edge effect: A1 minus A2 exact count over all 120 evaluation rows, per seed. "Useful" if positive for both seeds, "harmful" if negative for both, otherwise "inconclusive". The within-model intervention (intact-only vs disturbed-only exact rows) is reported for A1 and A3.
- Wrong acceptances (answered, at least one probe failed) are reported per set. Losses are reported next to gains.

## Not claimed
- The AST baseline is 100% by construction, because the targets are AST-defined (`gen.py` labeller). A learned reader must therefore justify itself on robustness, not on accuracy.
- With 2 seeds and 120 rows, the comparison is a screen, not a measured effect.

Hashes: `code.sha256`, `data.sha256` (in this folder).
