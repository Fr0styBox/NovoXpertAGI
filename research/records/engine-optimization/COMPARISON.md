# ERGT performance comparison

Measured on 24 December 2026 (UTC) on one Windows server, two CPU threads.

## Result

- The frontier closure cuts the model's computing time by about **34 to 41 percent** on A3 inputs of 363 and 719 tokens. All five rounds were faster in both measuring modes.
- A complete application request on those inputs took **16 to 21 percent** less time (medians). All five rounds were faster, but the ranges overlap.
- Inputs of 123 and 159 tokens show **no reliable gain**. Loading Python and the model takes most of such a request.
- **Peak memory did not change.**
- Kinship stories do not use the closure, so they gain nothing.

## Five versions

| | A. Original study core | B. Maintained ERGT-Core | C. Engine used by the application until now | D. New library, OPTIMIZED | E. Application with D |
| --- | --- | --- | --- | --- | --- |
| Source | Study archive, SHA-256 starts `197d791b` | main `151b25e`, reference path | `2a1b6fc` | `09379dc` | Research branch `823e6d7`, home `ergt-home-v3` |
| Outputs against C, same weights | 56 of 56 equal | 77 of 77 equal | Baseline | 77 of 77 equal | Same relations on 3 A3 texts and 2 stories |
| Model time, 363 tokens | Not timed | As C (same source) | 4.63 s | 2.74 s | Same worker as D |
| Model time, 719 tokens | Not timed | As C (same source) | 11.85 s | 7.77 s | Same worker as D |
| Whole request, 363 tokens | N/A | N/A | 12.71 s | N/A | 10.30 s |
| Whole request, 719 tokens | N/A | N/A | 19.83 s | N/A | 15.65 s |
| Peak memory, 719 tokens | Not measured | As C (same source) | 856 MiB | 857 MiB | Same worker as D |
| Returns decision and costs | N/A | Yes | No | Yes | Yes |

Column A is the study's core code with the served weights. The study used a larger model, another transport rule and another decision rule. Its reported results therefore do not describe the served reader. The A and B equality runs used 77 fixed problems; A has no counterpart for the 12 stories and 9 refusals. The model times of C and D come from the maintained library with REFERENCE and OPTIMIZED, whose core source equals `2a1b6fc`.

## Method

- One warm-up, then five rounds in alternating order. Median, with lowest and highest value in brackets.
- *Same process*: repeated readings in one process. *New process*: one process per reading, which also gives peak memory.
- *Request*: the worker started as the application starts it, from launch to answer.
- "Rounds faster" compares the two versions inside the same round.
- The panel and the equality rule were frozen by hash before any run.

## Model time: OPTIMIZED against REFERENCE

| Mode | Input | REFERENCE, s | OPTIMIZED, s | Change of median | Rounds faster |
| --- | --- | --- | --- | --- | --- |
| Same process | 123 tokens | 0.89 (0.47 to 1.07) | 0.67 (0.44 to 1.06) | Within noise | 4 of 5 |
| Same process | 159 tokens | 1.16 (0.94 to 1.45) | 1.01 (0.52 to 1.60) | Within noise | 3 of 5 |
| Same process | 363 tokens | 4.43 (3.89 to 4.99) | 2.72 (2.32 to 3.24) | 39% lower | 5 of 5 |
| Same process | 719 tokens | 18.27 (11.54 to 18.66) | 11.30 (7.31 to 12.92) | 38% lower | 5 of 5 |
| New process | 123 tokens | 0.64 (0.58 to 1.06) | 0.75 (0.61 to 0.82) | Within noise | 2 of 5 |
| New process | 159 tokens | 0.80 (0.76 to 1.61) | 0.80 (0.72 to 1.08) | No change | 5 of 5 |
| New process | 363 tokens | 4.63 (3.89 to 5.46) | 2.74 (2.34 to 4.66) | 41% lower | 5 of 5 |
| New process | 719 tokens | 11.85 (10.88 to 13.45) | 7.77 (7.06 to 10.07) | 34% lower | 5 of 5 |

## Whole request: new worker OPTIMIZED against the old worker

| Input | Old worker, s | New worker, s | Change of median | Rounds faster |
| --- | --- | --- | --- | --- |
| 123 tokens | 9.58 (7.86 to 11.13) | 9.30 (8.03 to 12.07) | Within noise | 3 of 5 |
| 159 tokens | 9.17 (8.56 to 12.28) | 8.62 (7.58 to 10.86) | Within noise | 4 of 5 |
| 363 tokens | 12.71 (11.10 to 14.38) | 10.30 (8.93 to 12.89) | 19% lower | 5 of 5 |
| 719 tokens | 19.83 (18.64 to 23.39) | 15.65 (15.05 to 19.75) | 21% lower | 5 of 5 |
| Short story | 8.45 (7.82 to 12.59) | 9.06 (8.30 to 11.40) | Within noise | 1 of 5 |
| Long story | 10.63 (8.97 to 12.07) | 9.85 (9.00 to 12.52) | Within noise | 2 of 5 |

Against the new worker's own REFERENCE profile, the long inputs were 16% and 20% lower.

## Peak memory, new process

| Input | REFERENCE, MiB | OPTIMIZED, MiB | Tiling, MiB | Both, MiB |
| --- | --- | --- | --- | --- |
| 123 tokens | 234 | 234 | 235 | 235 |
| 159 tokens | 250 | 251 | 248 | 249 |
| 363 tokens | 405 | 406 | 428 | 421 |
| 719 tokens | 856 | 857 | 858 | 859 |

## Pair-distance tiling: not adopted

Tiling gave bitwise equal outputs on all 77 problems. Alone it showed no reliable speed gain. Together with the frontier it was no better than the frontier alone within the spread. At 363 tokens it used 4 to 6 percent more memory.

## Limits

- One machine, one served A3 checkpoint, one problem per length, five rounds.
- The server also runs other services. Times vary between rounds, as the ranges show.
- The later end-to-end check ran each request once. At 363 tokens the new worker was slower there (18.2 s against 13.9 s). Single runs are not used as timing evidence, but they show how large the variation is.
- Earlier reports of lower memory came from a reduced output and from reading in regions. Neither is part of this version, and neither was measured again.
